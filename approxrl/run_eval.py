"""Query the trained policy across a grid of budgets, synthesise the results,
and compare against every baseline."""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch

from cells import library_verilog, ACTIONS
from env import TreeEnv, Query
from policy import Policy
from ppa import StructuralPPA, Calibrator, characterize, delay_table
from search import run_ga, run_random
from tree import build_uniform, metrics, emit_verilog
import synth
import vsim

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)

PREFS = {"ADP": [0.5, 0.5, 0.0],
         "PDP": [0.0, 0.5, 0.5],
         "AREA": [1.0, 0.0, 0.0]}


def read_pairs(path):
    a = np.fromfile(path, dtype=np.uint32)
    return a[0::2].copy(), a[1::2].copy()


def load(run_dir, tag=""):
    """tag selects a checkpoint kept by train.py --ckpt-at (e.g. '_ep2560')."""
    ck = torch.load(os.path.join(run_dir, f"model{tag}.pt"), map_location="cpu",
                    weights_only=False)
    with open(os.path.join(run_dir, f"log{tag}.json")) as f:
        log = json.load(f)
    a = ck["args"]
    net = Policy(d=a["d"], nlayer=a["layers"], ncol=2 * a["n"],
                 cond=not a["no_cond"], cond_mode=a.get("cond_mode", "film"))
    net.load_state_dict(ck["net"])
    net.eval()
    return net, log, a


@torch.no_grad()
def rollout(net, env, q, greedy=False, temp=1.0):
    env.reset(q)
    qv = torch.from_numpy(q.vec()).unsqueeze(0)
    while not env.done():
        x = torch.from_numpy(env.obs()).unsqueeze(0)
        m = torch.from_numpy(env.mask()).unsqueeze(0)
        ac = torch.tensor([env.t.j])
        lg, _ = net(x, qv, ac, m)
        if greedy:
            a = int(lg.argmax(-1))
        else:
            a = int(torch.distributions.Categorical(logits=lg / temp).sample())
        env.step(a)
    return env


@torch.no_grad()
def rollout_batch(net, envs, q, temp=1.0):
    """Run one episode per environment for the same query, in lockstep so the
    policy sees a batch; environment 0 decodes greedily, the others sample."""
    for e in envs:
        e.reset(q)
    qv = torch.from_numpy(q.vec())
    live = list(range(len(envs)))
    while True:
        live = [i for i in live if not envs[i].done()]
        if not live:
            break
        X = torch.from_numpy(np.stack([envs[i].obs() for i in live]))
        M = torch.from_numpy(np.stack([envs[i].mask() for i in live]))
        AC = torch.tensor([envs[i].t.j for i in live])
        lg, _ = net(X, qv.unsqueeze(0).expand(len(live), -1), AC, M)
        smp = torch.distributions.Categorical(logits=lg / temp).sample()
        grd = lg.argmax(-1)
        for k, i in enumerate(live):
            envs[i].step(int(grd[k]) if i == 0 else int(smp[k]))
    return envs


def eval_envs(targs, log, n, delays, pairs, rng, count):
    """Environments that reproduce the training conditions of a run: the same
    action space, the same mask and the mask's final kappa."""
    from train import allowed_actions
    allowed = allowed_actions(targs.get("no_42", False),
                              targs.get("no_drop", False))
    envs = [TreeEnv(n, delays, pairs, rng, allowed=allowed,
                    use_feas_mask=not targs.get("no_mask", False),
                    mask_mode=targs.get("mask", "kappa"),
                    slack=targs.get("mask_slack"))
            for _ in range(count)]
    if log.get("kappa_final"):
        for e in envs:
            e.set_kappa(log["kappa_final"])
    return envs


def cost_of(est, w, ref):
    p = np.array([est["area"] / ref["area"], est["delay"] / ref["delay"],
                  est["power"] / max(ref["p_total"], 1e-12)])
    return float(np.asarray(w) @ p), p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/main")
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--pairs15", default="/opt/aprl/pairs15_eval.bin")
    ap.add_argument("--nbudget", type=int, default=16)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--prefs", default="ADP,PDP,AREA")
    ap.add_argument("--search", action="store_true",
                    help="also run GA / random search baselines")
    ap.add_argument("--search-budget", type=int, default=1500)
    ap.add_argument("--out", default=os.path.join(OUT, "approxrl.json"))
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--ckpt", default="",
                    help="checkpoint tag kept by train.py --ckpt-at, e.g. _ep2560")
    ap.add_argument("--eps-lo", type=float, default=5e-4)
    ap.add_argument("--eps-hi", type=float, default=1e-1)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--designs", default=None,
                    help="directory that archives every reported netlist and "
                         "its action sequence (default: <run>/designs)")
    ap.add_argument("--query-mult", type=str, default="1.0",
                    help="comma-separated multiples of each budget at which the "
                         "policy is queried, one batch of samples each (the "
                         "mask then prunes at slack*mult*eps); samples are "
                         "always judged against the budget itself")
    ap.add_argument("--topk", type=int, default=1,
                    help="synthesize the k cheapest distinct feasible samples "
                         "(by the calibrated estimate) instead of only one")
    ap.add_argument("--synth-workers", type=int, default=2)
    a = ap.parse_args()
    if a.threads:
        torch.set_num_threads(a.threads)

    # rollouts sample from torch's RNG, so it must be seeded too or the
    # reported designs cannot be regenerated
    torch.manual_seed(a.seed)
    np.random.seed(a.seed)
    net, log, targs = load(a.run, a.ckpt)
    char = characterize()
    delays = delay_table(char)
    ppa = StructuralPPA(char)
    cal = Calibrator()
    if log.get("cal_state"):
        cal.load(log["cal_state"])
    ref = log["ref"]
    n = targs["n"]

    A, B = read_pairs(a.pairs)
    A15, B15 = (read_pairs(a.pairs15) if os.path.exists(a.pairs15)
                else (None, None))
    print(f"eval pairs: {len(A)}  ref area={ref['area']:.1f} "
          f"delay={ref['delay']:.4f} power={ref['p_total']*1e3:.4f} mW")

    rng = np.random.default_rng(a.seed)
    env = TreeEnv(n, delays, (A[:1 << 18], B[:1 << 18]), rng)
    envs = eval_envs(targs, log, n, delays, (A[:1 << 18], B[:1 << 18]), rng,
                     a.samples)
    # one bank of environments per query multiple, so that the trees of the
    # candidates of every batch survive until they are synthesized
    mults = [float(x) for x in a.query_mult.split(",")]
    banks = [envs] + [eval_envs(targs, log, n, delays,
                                (A[:1 << 18], B[:1 << 18]), rng, a.samples)
                      for _ in mults[1:]]
    lib = library_verilog()

    eps_grid = np.logspace(np.log10(a.eps_lo), np.log10(a.eps_hi), a.nbudget)
    vdir = a.designs or os.path.join(a.run, "designs")
    os.makedirs(vdir, exist_ok=True)
    rows = []
    t0 = time.time()
    for pname in a.prefs.split(","):
        w = PREFS[pname]
        for eps in eps_grid:
            tq = time.time()
            cands, seen = [], set()
            nfeas = 0
            first_feasible = None
            for qi, qm in enumerate(mults):
                q = Query(qm * eps, qm * eps, w)
                bank = banks[qi]
                rollout_batch(net, bank, q, temp=1.0)
                for s0, e in enumerate(bank):
                    s = qi * len(envs) + s0
                    m = e.evaluate()
                    feat, raw = ppa.features(e.t)
                    est = cal.apply(feat, raw)
                    c, _ = cost_of(est, w, ref)
                    if m["MRED"] <= eps:
                        nfeas += 1
                        if first_feasible is None:
                            first_feasible = s
                        key = tuple(e.actions)
                        if key not in seen:
                            seen.add(key)
                            cands.append(dict(c=c, m=m, tree=e.t, est=est,
                                              actions=list(e.actions),
                                              sample=s, mult=qm))
            if not cands:
                rows.append(dict(pref=pname, eps=float(eps), feasible=False,
                                 n_feasible_samples=0,
                                 seconds=time.time() - tq))
                print(f"  [{pname} eps={eps:.2e}] no feasible design")
                with open(a.out, "w") as f:
                    json.dump(rows, f, indent=1)
                continue
            cands = sorted(cands, key=lambda d: d["c"])[:max(1, a.topk)]
            jobs = []
            for r, best in enumerate(cands):
                v = lib + "\n" + emit_verilog(best["tree"], K=best["m"]["K"])
                tag = f"aprl_{pname}_{eps:.3e}" + (f"_r{r}" if r else "")
                stem = os.path.join(vdir, tag)
                with open(stem + ".v", "w") as fv:
                    fv.write(v)
                with open(stem + ".json", "w") as fj:
                    json.dump(dict(pref=pname, eps=float(eps), K=best["m"]["K"],
                                   actions=best["actions"],
                                   query_mult=best["mult"], rank=r), fj)
                jobs.append((v, tag))
            with ThreadPoolExecutor(max_workers=max(1, a.synth_workers)) as pool:
                reals = list(pool.map(lambda j: synth.synth(j[0], tag=j[1]),
                                      jobs))
            qrows = []
            for r, (best, real, (v, tag)) in enumerate(zip(cands, reals, jobs)):
                # exact metrics on the full evaluation pair set
                mm = metrics(best["tree"], A, B, K=best["m"]["K"])
                m15 = (metrics(best["tree"], A15, B15, K=best["m"]["K"])
                       if A15 is not None and r == 0 else {})
                # feasibility is decided on the FULL evaluation pair set, not
                # on the smaller set used inside the rollout loop: a design
                # can pass on a subset and still wrap catastrophically on a
                # rare small product.
                c_real, _ = cost_of(dict(area=real["area"], delay=real["delay"],
                                         power=real["p_total"]), w, ref)
                qrows.append(dict(pref=pname, eps=float(eps),
                                  feasible=bool(mm["MRED"] <= eps),
                                  MRED15=m15.get("MRED"), NMED15=m15.get("NMED"),
                                  MRED=mm["MRED"], NMED=mm["NMED"], ER=mm["ER"],
                                  MED=mm["MED"], WCE=mm["max_abs_err"],
                                  bias=mm["bias"],
                                  K=mm["K"], cells=best["tree"].n_cells(),
                                  est=best["est"],
                                  area=real["area"], delay=real["delay"],
                                  power=real["p_total"], adp=real["adp"],
                                  pdp=real["pdp"], n_gates=real["n_gates"],
                                  hist=hist_of(best["tree"]),
                                  n_feasible_samples=nfeas,
                                  first_feasible_sample=first_feasible,
                                  best_sample=best["sample"], rank=r,
                                  n_candidates=len(cands),
                                  query_mult=best["mult"], cost_real=c_real,
                                  netlist=tag + ".v"))
            # the answer of the query: the cheapest synthesized candidate that
            # meets the budget on the evaluation pairs (else the first one)
            ok = [x for x in qrows if x["feasible"]] or qrows[:1]
            pick = min(ok, key=lambda x: x["cost_real"])
            for x in qrows:
                x["selected"] = x is pick
                x["seconds"] = time.time() - tq
            rows += qrows
            print(f"  [{pname} eps={eps:.2e}] {len(qrows)} candidates; "
                  f"selected rank {pick['rank']}: MRED={pick['MRED']:.3e} "
                  f"adp={pick['adp']:.1f} ({time.time()-t0:.0f}s)", flush=True)
            with open(a.out, "w") as f:
                json.dump(rows, f, indent=1)

    if a.search:
        srows = []
        for pname in ("ADP",):
            w = PREFS[pname]
            for eps in (0.002, 0.01, 0.05):
                q = Query(eps, eps, w)
                for algo, fn in (("random", run_random), ("ga", run_ga)):
                    t1 = time.time()
                    r = fn(env, q, ppa, cal, ref, a.search_budget,
                           np.random.default_rng(a.seed))
                    if r is None:
                        srows.append(dict(algo=algo, pref=pname, eps=eps,
                                          feasible=False))
                        continue
                    env.reset(q)
                    from search import decode
                    decode(env, np.array(r["genome"]))
                    mm = metrics(env.t, A, B)
                    v = lib + "\n" + emit_verilog(env.t, K=mm["K"])
                    real = synth.synth(v, tag=f"{algo}_{eps}")
                    srows.append(dict(algo=algo, pref=pname, eps=float(eps),
                                      feasible=True, MRED=mm["MRED"],
                                      NMED=mm["NMED"], area=real["area"],
                                      delay=real["delay"],
                                      power=real["p_total"], adp=real["adp"],
                                      pdp=real["pdp"],
                                      budget=a.search_budget,
                                      seconds=time.time() - t1))
                    print(f"  [{algo} eps={eps:.2e}] MRED={mm['MRED']:.3e} "
                          f"adp={real['adp']:.1f} ({time.time()-t1:.0f}s)",
                          flush=True)
                    with open(os.path.join(OUT, "search.json"), "w") as f:
                        json.dump(srows, f, indent=1)
    print(f"done in {time.time()-t0:.0f}s")


def hist_of(t):
    h = {}
    for c in t.cells:
        h[c.spec.name] = h.get(c.spec.name, 0) + 1
    h["_dropped"] = len(t.dropped)
    return h


if __name__ == "__main__":
    main()
