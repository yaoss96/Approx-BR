"""Lagrangian PPO training loop with periodic synthesis calibration.

    reward_T = -( w . p )  -  lambda_phi(q) . [g(x)]_+

with p the calibrated PPA vector normalised by the exact multiplier and g the
constraint residuals (MRED-eps, NMED-delta).  lambda is produced by a small
network conditioned on the query, because a single scalar that enforces
eps=0.1% destroys exploration at eps=5%.
"""

from __future__ import annotations

import argparse
import json
import os
import time

import numpy as np
import torch
import torch.nn.functional as F

from cells import ACTIONS, N_ACTIONS
from env import TreeEnv, Query, sample_query
from policy import Policy, Dual
from ppa import StructuralPPA, Calibrator, characterize, delay_table
from tree import build_uniform, metrics, emit_verilog
import synth

torch.set_num_threads(max(1, (os.cpu_count() or 4) - 1))


def make_pairs(n, N, seed):
    g = np.random.default_rng(seed)
    hi = 1 << n
    return (g.integers(0, hi, N, dtype=np.int64).astype(np.uint32),
            g.integers(0, hi, N, dtype=np.int64).astype(np.uint32))


class Trainer:
    def __init__(self, args):
        self.a = args
        if args.threads:
            torch.set_num_threads(args.threads)
        torch.manual_seed(args.seed)
        np.random.seed(args.seed)
        self.rng = np.random.default_rng(args.seed)

        self.char = characterize()
        self.delays = delay_table(self.char)
        self.ppa = StructuralPPA(self.char)
        self.cal = Calibrator()

        self.pairs = make_pairs(args.n, args.sim_pairs, args.seed + 1)
        self.ncol = 2 * args.n

        # exact reference design
        self.ref = self._reference()
        print(f"[ref] exact multiplier: area={self.ref['area']:.1f} um^2  "
              f"delay={self.ref['delay']:.4f} ns  "
              f"power={self.ref['p_total']*1e3:.4f} mW")

        self.net = Policy(d=args.d, nlayer=args.layers, ncol=self.ncol,
                          cond=not args.no_cond, cond_mode=args.cond_mode)
        self.dual = Dual()
        init_log = {}
        if args.init_from:
            # continue the training of an earlier run: its policy, its dual
            # network and (below) its calibration and mask constant
            ck = torch.load(os.path.join(args.init_from, "model.pt"),
                            map_location="cpu", weights_only=False)
            sd = dict(ck["net"])
            if sd["pos"].shape != self.net.pos.shape:
                # another operand width: the positional embeddings are
                # resampled to the new number of columns, which the column
                # features are already normalized by
                p = torch.nn.functional.interpolate(
                    sd["pos"].transpose(1, 2), size=self.ncol, mode="linear",
                    align_corners=True)
                sd["pos"] = p.transpose(1, 2).contiguous()
            self.net.load_state_dict(sd)
            self.dual.load_state_dict(ck["dual"])
            with open(os.path.join(args.init_from, "log.json")) as f:
                init_log = json.load(f)
        # Rollouts always run the CPU copy of the policy (batches of 16 are
        # latency-bound); with --device cuda the PPO update trains a GPU copy
        # whose weights are copied back after every update.
        self.dev = torch.device(args.device)
        if self.dev.type == "cuda":
            import copy
            self.net_upd = copy.deepcopy(self.net).to(self.dev)
        else:
            self.net_upd = self.net
        self.opt = torch.optim.Adam(self.net_upd.parameters(), lr=args.lr)
        self.dopt = torch.optim.Adam(self.dual.parameters(), lr=args.lr_dual)

        self.allowed = self._allowed()
        self.envs = [TreeEnv(args.n, self.delays, self.pairs, self.rng,
                             allowed=self.allowed,
                             use_feas_mask=not args.no_mask,
                             mask_mode=args.mask, slack=args.mask_slack)
                     for _ in range(args.nenv)]
        self.log = []
        self.archive = {}
        self.nsynth = 0
        # out-of-sample check of the evaluator: every synthesized design is
        # first predicted by the calibration fitted on the designs before it
        self.holdout = []
        self.tm = dict(rollout=0.0, t1=0.0, t2=0.0, t3=0.0, ppo=0.0,
                       dual=0.0, calfit=0.0, t3_async=0.0)
        # With --synth-workers > 0, tier-3 runs in background threads: the
        # reward never uses the synthesized value, only the calibration does,
        # so results are folded into the calibrator as they arrive.
        self.nsubmit = 0
        self.pending = []
        self.pool = None
        if args.synth_workers > 0:
            from concurrent.futures import ThreadPoolExecutor
            self.pool = ThreadPoolExecutor(max_workers=args.synth_workers)
        from env import KAPPA0
        self.kappa = init_log.get("kappa_final", KAPPA0)
        if init_log.get("cal_state") and not getattr(args, "reset_cal", False):
            self.cal.load(init_log["cal_state"])

    # ------------------------------------------------------------------
    def _allowed(self):
        return allowed_actions(self.a.no_42, self.a.no_drop)

    def _reference(self):
        """Exact multiplier that normalizes area, delay and power.

        'dadda' is a stage-based Dadda tree of full/half adders; 'greedy' is
        the single-pass tree of exact 4:2 counters used by the conference
        version, which is 2.4x worse in ADP in the same flow."""
        if self.a.ref == "dadda":
            import exact_trees
            v = lib_verilog() + "\n" + exact_trees.build(
                "dadda", self.a.n).verilog(K=0)
            return synth.synth(v, tag="exact_dadda")
        t = build_uniform(self.a.n, "EX4:2", self.delays)
        v = ref_verilog(t, self.a.n)
        return synth.synth(v, tag="exact")

    def _query(self):
        if self.a.no_cond:
            return Query(self.a.fixed_eps, self.a.fixed_eps, [0.5, 0.5, 0.0])
        return sample_query(self.rng, (self.a.eps_lo, self.a.eps_hi))

    # ------------------------------------------------------------------
    def evaluate_design(self, env, do_synth=False):
        t0 = time.time()
        m = env.evaluate()
        t1 = time.time()
        feat, raw = self.ppa.features(env.t)
        est = (dict(area=raw["area"], delay=raw["delay"], power=raw["power"])
               if self.a.no_calib else self.cal.apply(feat, raw))
        t2 = time.time()
        real = None
        if do_synth and self.pool is not None:
            v = lib_verilog() + "\n" + env.verilog(m["K"])
            self.nsubmit += 1
            self.pending.append((self.pool.submit(self._timed_synth, v), feat,
                                 dict(n_before=self.cal.n(), pred=est, raw=raw,
                                      mred=m["MRED"])))
        elif do_synth:
            self.nsubmit += 1
            try:
                v = env.verilog(m["K"])
                real = synth.synth(lib_verilog() + "\n" + v)
                self.holdout.append(dict(
                    n_before=self.cal.n(), pred=est, raw=raw,
                    real=dict(area=real["area"], delay=real["delay"],
                              power=real["p_total"]),
                    mred=m["MRED"]))
                self.cal.add(feat, real)
                self.nsynth += 1
            except Exception as e:                     # pragma: no cover
                print("  [synth failed]", str(e)[:200])
        self.tm["t1"] += t1 - t0
        self.tm["t2"] += t2 - t1
        self.tm["t3"] += time.time() - t2
        return m, est, real, feat

    @staticmethod
    def _timed_synth(v):
        t0 = time.time()
        return synth.synth(v), time.time() - t0

    def _drain(self, wait=False):
        """Fold finished background syntheses into the calibrator."""
        keep = []
        for fut, feat, rec in self.pending:
            if not (wait or fut.done()):
                keep.append((fut, feat, rec))
                continue
            try:
                real, dt = fut.result()
            except Exception as e:                     # pragma: no cover
                print("  [synth failed]", str(e)[:200])
                continue
            self.tm["t3_async"] += dt
            rec["real"] = dict(area=real["area"], delay=real["delay"],
                               power=real["p_total"])
            self.holdout.append(rec)
            self.cal.add(feat, real)
            self.nsynth += 1
        self.pending = keep

    def reward(self, q: Query, m, est):
        p = np.array([est["area"] / self.ref["area"],
                      est["delay"] / self.ref["delay"],
                      est["power"] / max(self.ref["p_total"], 1e-12)])
        cost = float(q.w @ p)
        # log-scale constraint residual: a design 30x over budget should not
        # produce a reward 30x larger in magnitude than the whole cost term
        g = np.array([max(0.0, np.log10(max(m["MRED"], 1e-12) / q.eps)),
                      max(0.0, np.log10(max(m["NMED"], 1e-15) / q.delta))])
        return cost, g, p

    # ------------------------------------------------------------------
    def collect(self, nep):
        """Run `nep` episodes across the parallel envs, return a flat batch."""
        buf = dict(x=[], q=[], act=[], mask=[], a=[], logp=[], val=[], ret=[])
        eps_done = 0
        A = self.a
        qs = [self._query() for _ in self.envs]
        for e, q in zip(self.envs, qs):
            e.reset(q)
        traj = [[] for _ in self.envs]
        stats = []
        while eps_done < nep:
            live = [i for i, e in enumerate(self.envs) if not e.done()]
            if not live:
                break
            X = np.stack([self.envs[i].obs() for i in live])
            Q = np.stack([self.envs[i].q.vec() for i in live])
            M = np.stack([self.envs[i].mask() for i in live])
            AC = np.array([self.envs[i].t.j for i in live])
            with torch.no_grad():
                lg, vl = self.net(torch.from_numpy(X), torch.from_numpy(Q),
                                  torch.from_numpy(AC).long(),
                                  torch.from_numpy(M))
                dist = torch.distributions.Categorical(logits=lg)
                act = dist.sample()
                lp = dist.log_prob(act)
            for k, i in enumerate(live):
                traj[i].append((X[k], Q[k], AC[k], M[k], int(act[k]),
                                float(lp[k]), float(vl[k])))
                self.envs[i].step(int(act[k]))
            for i in live:
                if self.envs[i].done():
                    st = self._finish(i, buf, traj)
                    stats.append(st)
                    eps_done += 1
                    traj[i] = []
                    if eps_done < nep:
                        self.envs[i].reset(self._query())
        return buf, stats

    def _finish(self, i, buf, traj):
        env = self.envs[i]
        q = env.q
        do_syn = (self.nsubmit < self.a.max_synth and
                  self.rng.random() < self.a.synth_prob)
        m, est, real, feat = self.evaluate_design(env, do_syn)
        cost, g, p = self.reward(q, m, est)
        if self.a.fixed_lambda is not None:
            lam = np.array([self.a.fixed_lambda, self.a.fixed_lambda])
        else:
            with torch.no_grad():
                lam = self.dual(
                    torch.from_numpy(q.vec()).unsqueeze(0))[0].numpy()
        R = -cost - float(lam @ g)
        for (x, qq, ac, mk, a, lp, vl) in traj[i]:
            buf["x"].append(x); buf["q"].append(qq); buf["act"].append(ac)
            buf["mask"].append(mk); buf["a"].append(a); buf["logp"].append(lp)
            buf["val"].append(vl); buf["ret"].append(R)
        key = self._bin(q.eps)
        rec = dict(eps=q.eps, mred=m["MRED"], nmed=m["NMED"], cost=cost,
                   feas=bool(g.sum() <= 0), area=est["area"],
                   delay=est["delay"], power=est["power"], K=m["K"])
        if rec["feas"]:
            cur = self.archive.get(key)
            if cur is None or cost < cur["cost"]:
                self.archive[key] = dict(rec, w=q.w.tolist(),
                                         cells=len(env.t.cells))
        gs = [float(np.log10(max(m["MRED"], 1e-12) / q.eps)),
              float(np.log10(max(m["NMED"], 1e-15) / q.delta))]
        return dict(rec, g=float(g.sum()), R=R, lam=float(lam[0]),
                    steps=len(traj[i]), real=real, qvec=q.vec().tolist(),
                    gvec=g.tolist(), gsigned=gs)

    @staticmethod
    def _bin(eps):
        return round(float(np.log10(eps)) * 4) / 4.0

    # ------------------------------------------------------------------
    def update(self, buf):
        d = self.dev
        X = torch.from_numpy(np.stack(buf["x"])).to(d)
        Q = torch.from_numpy(np.stack(buf["q"])).to(d)
        AC = torch.from_numpy(np.array(buf["act"])).long().to(d)
        M = torch.from_numpy(np.stack(buf["mask"])).to(d)
        Aa = torch.from_numpy(np.array(buf["a"])).long().to(d)
        LP = torch.from_numpy(np.array(buf["logp"], dtype=np.float32)).to(d)
        V = torch.from_numpy(np.array(buf["val"], dtype=np.float32)).to(d)
        R = torch.from_numpy(np.array(buf["ret"], dtype=np.float32)).to(d)
        adv = R - V
        adv = (adv - adv.mean()) / (adv.std() + 1e-6)
        nb = len(Aa)
        idx = np.arange(nb)
        for _ in range(self.a.epochs):
            self.rng.shuffle(idx)
            for s in range(0, nb, self.a.minibatch):
                b = torch.from_numpy(idx[s:s + self.a.minibatch]).long().to(d)
                lg, vl = self.net_upd(X[b], Q[b], AC[b], M[b])
                dist = torch.distributions.Categorical(logits=lg)
                lp = dist.log_prob(Aa[b])
                ratio = torch.exp(lp - LP[b])
                a1 = ratio * adv[b]
                a2 = torch.clamp(ratio, 1 - 0.2, 1 + 0.2) * adv[b]
                loss = (-torch.min(a1, a2).mean()
                        + 0.5 * F.mse_loss(vl, R[b])
                        - self.a.ent * dist.entropy().mean())
                self.opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.net_upd.parameters(), 0.5)
                self.opt.step()
        if self.net_upd is not self.net:
            self.net.load_state_dict({k: v.cpu() for k, v in
                                      self.net_upd.state_dict().items()})

    def update_dual(self, stats):
        if not stats or self.a.fixed_lambda is not None:
            return
        Q = torch.from_numpy(np.stack(
            [np.asarray(s["qvec"], dtype=np.float32) for s in stats]))
        # The dual ascent uses the *signed* residual, not the clipped one the
        # reward uses.  With the clipped form lambda only ever rises: once the
        # policy is feasible the gradient is exactly zero, lambda stays pinned
        # at its cap, and the constraint term dwarfs the cost term -- which
        # shows up as a policy that spends only a third of the error budget.
        # A signed residual lets lambda fall again once there is slack, so the
        # policy is pushed back up against the constraint.
        g = torch.tensor([s["gsigned"] for s in stats], dtype=torch.float32)
        lam = self.dual(Q)
        loss = -(lam * g).mean()          # dual ascent
        self.dopt.zero_grad()
        loss.backward()
        self.dopt.step()

    # ------------------------------------------------------------------
    def run(self):
        A = self.a
        t0 = time.time()
        ep = 0
        it = 0
        while ep < A.episodes:
            tc = time.time()
            ev0 = self.tm["t1"] + self.tm["t2"] + self.tm["t3"]
            buf, stats = self.collect(A.ep_per_iter)
            # rollout = environment stepping and policy inference only
            self.tm["rollout"] += (time.time() - tc) - (
                self.tm["t1"] + self.tm["t2"] + self.tm["t3"] - ev0)
            tu = time.time()
            self.update(buf)
            self.tm["ppo"] += time.time() - tu
            tu = time.time()
            self.update_dual(stats)
            self.tm["dual"] += time.time() - tu
            ep += len(stats)
            it += 1
            tu = time.time()
            self._drain()
            if self.cal.n() >= 8:
                self.cal.fit()
            self.tm["calfit"] += time.time() - tu
            # re-estimate the MRED/NMED ratio used by the feasibility mask
            ks = [s["mred"] / s["nmed"] for s in stats if s["nmed"] > 0]
            if ks:
                self.kappa = 0.7 * self.kappa + 0.3 * float(np.median(ks))
                for e in self.envs:
                    e.set_kappa(self.kappa)
            feas = np.mean([s["feas"] for s in stats])
            slack = np.mean([(s["eps"] - s["mred"]) / s["eps"] for s in stats])
            print(f"[it {it:3d}] ep={ep:5d} feas={feas:5.2f} "
                  f"slack={slack:+.3f} cost={np.mean([s['cost'] for s in stats]):.4f} "
                  f"R={np.mean([s['R'] for s in stats]):+.4f} "
                  f"lam={np.mean([s['lam'] for s in stats]):.2f} "
                  f"kap={self.kappa:5.1f} "
                  f"syn={self.nsynth} cal={self.cal.n()} "
                  f"t={time.time()-t0:6.0f}s", flush=True)
            self.log.append(dict(it=it, ep=ep, feas=float(feas),
                                 slack=float(slack), nsynth=self.nsynth,
                                 cost=float(np.mean([s['cost'] for s in stats])),
                                 R=float(np.mean([s['R'] for s in stats])),
                                 lam=float(np.mean([s['lam'] for s in stats])),
                                 kappa=float(self.kappa),
                                 t=time.time() - t0, tm=dict(self.tm),
                                 cal=self.cal.report()))
            self.save()
            for c in A.ckpt_at:
                if ep - len(stats) < c <= ep:
                    import shutil
                    shutil.copy(os.path.join(A.out, "model.pt"),
                                os.path.join(A.out, f"model_ep{c}.pt"))
                    shutil.copy(os.path.join(A.out, "log.json"),
                                os.path.join(A.out, f"log_ep{c}.json"))
        if self.pool is not None:
            self._drain(wait=True)
            if self.cal.n() >= 8:
                self.cal.fit()
            self.pool.shutdown()
            self.save()
        print(f"done in {time.time()-t0:.0f}s, {self.nsynth} synthesis runs")

    def save(self):
        os.makedirs(self.a.out, exist_ok=True)
        torch.save(dict(net=self.net.state_dict(), dual=self.dual.state_dict(),
                        args=vars(self.a)),
                   os.path.join(self.a.out, "model.pt"))
        with open(os.path.join(self.a.out, "log.json"), "w") as f:
            json.dump(dict(log=self.log, archive=self.archive,
                           kappa_final=self.kappa,
                           ref=self.ref, ref_kind=self.a.ref,
                           nsynth=self.nsynth,
                           cal=self.cal.report(),
                           cal_state=self.cal.state(),
                           holdout=self.holdout, tm=self.tm), f, indent=1)


# ---------------------------------------------------------------------------

def allowed_actions(no_42=False, no_drop=False):
    """Action-space restrictions used by the ablations.  Evaluation must apply
    the same restrictions: the policy outputs logits for every action, and
    those of actions it never trained with are arbitrary."""
    from cells import N_ACTIONS as NA, IDX_DROP1, IDX_DROPALL
    m = np.ones(NA, dtype=bool)
    if no_42:
        for i, act in enumerate(ACTIONS):
            if act.kind == "apx" and act.arity == 4:
                m[i] = False
    if no_drop:
        m[IDX_DROP1] = m[IDX_DROPALL] = False
    return m


def lib_verilog():
    from cells import library_verilog
    return library_verilog()


def ref_verilog(t, n):
    return lib_verilog() + "\n" + emit_verilog(t, K=0)


def get_args(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=16)
    p.add_argument("--episodes", type=int, default=3000)
    p.add_argument("--ep-per-iter", type=int, default=32)
    p.add_argument("--nenv", type=int, default=16)
    p.add_argument("--sim-pairs", type=int, default=1 << 16)
    p.add_argument("--d", type=int, default=64)
    p.add_argument("--layers", type=int, default=3)
    p.add_argument("--lr", type=float, default=3e-4)
    p.add_argument("--lr-dual", type=float, default=1e-2)
    p.add_argument("--ent", type=float, default=0.01)
    p.add_argument("--epochs", type=int, default=4)
    p.add_argument("--minibatch", type=int, default=512)
    p.add_argument("--eps-lo", type=float, default=-3.3)
    p.add_argument("--eps-hi", type=float, default=-1.0)
    p.add_argument("--synth-prob", type=float, default=0.05)
    p.add_argument("--max-synth", type=int, default=400)
    p.add_argument("--no-cond", action="store_true")
    p.add_argument("--no-mask", action="store_true",
                   help="disable the budget-feasibility action mask")
    p.add_argument("--mask", choices=("kappa", "sim"), default="kappa",
                   help="feasibility mask: committed-error proxy scaled by "
                        "kappa, or the simulated error of the partial design")
    p.add_argument("--mask-slack", type=float, default=None,
                   help="sim mask: prune above slack * eps (default: "
                        "APRL_SIM_SLACK, else 1.0)")
    p.add_argument("--no-drop", action="store_true",
                   help="remove DROP1/DROPALL from the action space")
    p.add_argument("--no-42", action="store_true",
                   help="remove the approximate 4:2 catalogue")
    p.add_argument("--no-calib", action="store_true",
                   help="use the raw structural model (no tier-3 calibration)")
    p.add_argument("--fixed-lambda", type=float, default=None,
                   help="replace the learned dual with a constant multiplier")
    p.add_argument("--fixed-eps", type=float, default=0.01)
    p.add_argument("--cond-mode", choices=("film", "concat"), default="film",
                   help="how the query conditions the encoder (ablation)")
    p.add_argument("--ref", choices=("dadda", "greedy"), default="dadda",
                   help="exact multiplier that normalizes the cost")
    p.add_argument("--threads", type=int, default=0,
                   help="torch threads (0: leave the module default)")
    p.add_argument("--ckpt-at", type=int, nargs="*", default=[],
                   help="also keep model_ep<N>.pt / log_ep<N>.json at these "
                        "episode counts")
    p.add_argument("--device", default="cpu",
                   help="device of the PPO update (rollouts stay on the CPU)")
    p.add_argument("--synth-workers", type=int, default=0,
                   help="background tier-3 workers (0: synchronous, as in the "
                        "conference version)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", type=str, default="runs/main")
    p.add_argument("--init-from", type=str, default=None,
                   help="run directory whose final policy, dual network, "
                        "calibration and mask constant training continues from")
    p.add_argument("--reset-cal", action="store_true",
                   help="with --init-from: start with an empty calibration "
                        "(another technology, whose synthesis results the "
                        "calibration of the earlier run does not describe)")
    return p.parse_args(argv)


if __name__ == "__main__":
    Trainer(get_args()).run()
