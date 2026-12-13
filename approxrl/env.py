"""The approximation-aware compressor-tree MDP.

An episode builds one complete multiplier.  At every step the policy places one
cell into the active column (or drops bits from it); the reward is emitted only
at termination, from the finished, synthesised design.
"""

from __future__ import annotations

import os

import numpy as np

from cells import (ACTIONS, N_ACTIONS, ARITY, IDX_DROP1, IDX_DROPALL,
                   CELL_ACTIONS)
from tree import Tree, metrics, emit_verilog, mixture_pairs

MAX_STEPS = 600
# slack on the budget-feasibility mask (see TreeEnv._committed_err)
MASK_SLACK = float(os.environ.get("APRL_MASK_SLACK", "1.5"))
# initial MRED/NMED ratio; re-estimated online from finished episodes
KAPPA0 = float(os.environ.get("APRL_KAPPA0", "30.0"))

# simulated mask: the operand pairs it simulates the partial design on, their
# seed (fixed, so training and evaluation use the same pairs, none of which is
# an evaluation pair), and its slack on the MRED budget
MASK_PAIRS = int(os.environ.get("APRL_MASK_PAIRS", "1024"))
TERM_PAIRS = 1 << 14              # terminal metrics of the "sim" mode
MASK_SEED = 2029
SIM_SLACK = float(os.environ.get("APRL_SIM_SLACK", "1.0"))
# arrival times enter the observation in units of 12 Nangate45 ns; in another
# technology (APRL_TECH) they are first rescaled by the ratio of the exact
# full adder's delay, so that the policy sees the same depth in full-adder
# delays (a factor of exactly 1 in Nangate45)
FA_NANGATE45 = 0.08530


def _at_norm(delays):
    if not os.environ.get("APRL_TECH") or "EX3:2" not in delays:
        return 12.0
    return 12.0 * delays["EX3:2"][0] / FA_NANGATE45

# mean |local error| of each approximate cell over uniform inputs; a constant
# per cell, cached because the mask and the observation need it every step
_MAE = {}


def _mean_abs_err(spec):
    v = _MAE.get(spec.name)
    if v is None:
        v = _MAE[spec.name] = np.mean(np.abs(spec.err))
    return v


# per input pattern (inputs[0] = LSB): the output bits and the local error of
# a cell, with the bit encoding of tree.simulate -- the exact 4:2 emits its two
# carries in thermometer form, every other cell as sum + 2 * carry
_LUT = {}


def _lut(spec):
    v = _LUT.get(spec.name)
    if v is None:
        k = spec.arity
        m = np.arange(1 << k)
        x = [(m >> i) & 1 for i in range(k)]
        if spec.kind == "exact" and k == 5:
            s1 = x[0] ^ x[1] ^ x[2]
            c1 = (x[0] & x[1]) | (x[1] & x[2]) | (x[0] & x[2])
            c2 = (s1 & x[3]) | (x[3] & x[4]) | (s1 & x[4])
            outs = [s1 ^ x[3] ^ x[4], c1 | c2, c1 & c2]
        else:
            tt = np.asarray(spec.tt)
            outs = [tt & 1] + [(tt >> (1 + q)) & 1
                               for q in range(spec.n_carry)]
        v = _LUT[spec.name] = ([o.astype(np.uint8) for o in outs],
                               np.asarray(spec.err, dtype=np.int64))
    return v


class Query:
    """A user request: error budget + PPA preference."""
    __slots__ = ("eps", "delta", "w")

    def __init__(self, eps, delta, w):
        self.eps = float(eps)          # MRED bound
        self.delta = float(delta)      # NMED bound
        self.w = np.asarray(w, dtype=np.float32)   # (area, delay, power)

    def vec(self):
        return np.array([np.log10(self.eps), np.log10(max(self.delta, 1e-12)),
                         self.w[0], self.w[1], self.w[2]], dtype=np.float32)

    def __repr__(self):
        return (f"Query(eps={self.eps:.4g}, delta={self.delta:.3g}, "
                f"w={np.round(self.w,2).tolist()})")


def sample_query(rng, eps_range=(-3.3, -1.0)):
    le = rng.uniform(*eps_range)
    eps = 10.0 ** le
    # NMED budget kept loosely consistent with the MRED budget
    delta = eps * 10.0 ** rng.uniform(-1.0, 0.0)
    w = rng.dirichlet([1.0, 1.0, 1.0]).astype(np.float32)
    return Query(eps, delta, w)


class TreeEnv:
    """Vectorisable single-episode environment."""

    def __init__(self, n, delays, sim_pairs, rng=None, allowed=None,
                 use_feas_mask=True, mask_mode="kappa", slack=None):
        self.n = n
        self.delays = delays
        self.at_norm = _at_norm(delays)
        self.A, self.B = sim_pairs
        self.rng = rng or np.random.default_rng(0)
        self.q = None
        self.t = None
        # ablation hooks: restrict the action space / disable the mask
        self.allowed = (np.ones(N_ACTIONS, dtype=bool) if allowed is None
                        else np.asarray(allowed, dtype=bool))
        self.use_feas_mask = use_feas_mask
        self.kappa = KAPPA0
        # "kappa": mask on the committed-error proxy (see _committed_err);
        # "sim": mask on the error of the partial design, simulated on a fixed
        # batch of operand pairs (see _sim_mask)
        assert mask_mode in ("kappa", "sim"), mask_mode
        self.mask_mode = mask_mode
        # the sim mask prunes at slack * eps (APRL_SIM_SLACK if not given)
        self.slack = SIM_SLACK if slack is None else float(slack)
        if mask_mode == "sim":
            # Uniform samples underestimate MRED, which small products
            # dominate; both the mask and the terminal metrics therefore use
            # importance-weighted mixture pairs (tree.mixture_pairs).
            mA, mB, w = mixture_pairs(n, MASK_PAIRS, MASK_SEED)
            mA, mB = mA.astype(np.int64), mB.astype(np.int64)
            self._prod = mA * mB
            nz = self._prod != 0
            # means over uniform operands: E[v] = v @ _mw, MRED = |e| @ _inv
            self._mw = w / MASK_PAIRS
            self._inv = (np.where(nz, w / np.maximum(self._prod, 1), 0.0)
                         / MASK_PAIRS / (1.0 - 2.0 ** -n) ** 2)
            self._abit = [((mA >> i) & 1).astype(np.uint8) for i in range(n)]
            self._bbit = [((mB >> i) & 1).astype(np.uint8) for i in range(n)]
            self._term = mixture_pairs(n, TERM_PAIRS, MASK_SEED + 1)
            # approximate cells grouped by arity, with stacked error tables
            self._apx = {}
            for i, a in enumerate(ACTIONS):
                if a.kind == "apx":
                    self._apx.setdefault(a.arity, []).append(i)
            self._apx_err = {k: np.stack([_lut(ACTIONS[i])[1] for i in v])
                             for k, v in self._apx.items()}

    # -- lifecycle ----------------------------------------------------------
    def reset(self, q: Query):
        self.q = q
        self.t = Tree(self.n, self.delays)
        self.steps = 0
        self.actions = []          # replaying these rebuilds the same tree
        self.committed = None      # cached lower bound on error
        if self.mask_mode == "sim":
            # bit of every signal on the mask's pairs, indexed by signal id
            self._bit = [self._abit[s.src[1]] & self._bbit[s.src[2]]
                         for s in self.t.sigs]
            self._E = np.zeros(MASK_PAIRS, dtype=np.int64)
            self._ndrop = 0
            self._pm = 0.0
        return self.obs()

    def done(self):
        return self.t.done() or self.steps >= MAX_STEPS

    # -- observation --------------------------------------------------------
    def obs(self):
        """Per-column token matrix (ncol, F) plus the query vector."""
        t = self.t
        nc = t.ncol
        F = 8
        x = np.zeros((nc, F), dtype=np.float32)
        for j in range(nc):
            h = len(t.cols[j])
            x[j, 0] = h / 16.0
            x[j, 1] = 1.0 if j == t.j else 0.0
            x[j, 2] = 1.0 if j < t.j else 0.0
            x[j, 3] = j / nc
            if h:
                ats = [s.at for s in t.cols[j]]
                x[j, 4] = max(ats) / self.at_norm
                x[j, 5] = min(ats) / self.at_norm
        # committed error summary, shared across all tokens: the proxy of the
        # kappa mask, or the share of the budget the partial design uses
        if self.mask_mode == "sim":
            x[:, 6] = max(np.log10(max(self._pm, 1e-9) / self.q.eps), -6.0) / 6.0
        else:
            ce = self._committed_err()
            x[:, 6] = np.log10(max(ce, 1e-12)) / 6.0
        x[:, 7] = t.j / nc
        return x

    def _committed_err(self):
        """Conservative estimate of the MED already committed by the placed
        approximate cells and by the dropped bits.

        Because |sum of errors| <= sum of |errors|, this is an *upper* bound on
        the magnitude of the error contributed so far (cancellation between
        cells can only reduce it).  Masking on it therefore never lets a design
        exceed the budget through already-placed cells; it can occasionally be
        conservative, which is why the mask carries a slack factor and why the
        terminal constraint check remains the authority.
        """
        t = self.t
        acc = 0.0
        for c in t.cells:
            if c.spec.kind == "apx":
                m = _mean_abs_err(c.spec)
                acc += m * (2.0 ** c.col)
        for s in t.dropped:
            acc += 0.5 * (2.0 ** s.col)
        return acc

    # -- action masking -----------------------------------------------------
    def mask(self):
        t = self.t
        h = t.height(t.j)
        m = np.zeros(N_ACTIONS, dtype=bool)
        for i in CELL_ACTIONS:
            if h >= ARITY[i]:
                m[i] = True
        if h > 0:
            m[IDX_DROP1] = True
            m[IDX_DROPALL] = True
        m &= self.allowed
        if self.use_feas_mask and self.mask_mode == "sim":
            self._sim_mask(m)
        # budget-feasibility mask: prune actions whose committed error bound
        # would already blow the budget.  The bound is in MED units, so it is
        # converted to MRED with the online factor kappa (see set_kappa);
        # MASK_SLACK keeps it from being over-conservative, since the bound
        # ignores cancellation between cells.
        elif self.use_feas_mask:
            lim = MASK_SLACK * self.q.eps * self._denom() / self.kappa
            base = self._committed_err()
            if base < lim:
                for i in np.flatnonzero(m):
                    if base + self._extra_err(i) > lim:
                        m[i] = False
        if not m.any():                 # never leave the agent stuck
            for i in CELL_ACTIONS:
                if h >= ARITY[i] and ACTIONS[i].kind == "exact":
                    m[i] = True
            if not m.any():
                m[IDX_DROP1] = True
        return m

    # -- simulated mask -----------------------------------------------------
    def _pmred(self, E):
        """MRED on the mask's pairs of designs whose accumulated errors are
        the rows of E, with the compensation constant and the CPA wraparound
        chosen as tree.metrics chooses them for a finished design."""
        mod = (1 << (2 * self.n)) - 1
        K = np.rint(-(E @ self._mw))[:, None].astype(np.int64)
        w0 = np.abs(((self._prod + E) & mod) - self._prod)
        if not K.any():
            return w0 @ self._inv
        wk = np.abs(((self._prod + K + E) & mod) - self._prod)
        use = wk @ self._mw < w0 @ self._mw
        return np.where(use, wk @ self._inv, w0 @ self._inv)

    def _sim_mask(self, m):
        """Prune the cells and drops that would take the MRED of the partial
        design above the budget.  Exact cells add no error and stay legal, so
        an exact completion always remains.  The estimate is not a bound:
        later cells add error and can cancel some, which the terminal
        constraint and the final verification account for."""
        lim = self.slack * self.q.eps
        if self._pm > lim:               # already infeasible: as in kappa mode
            return
        t = self.t
        j = t.j
        col = t.cols[j]
        if not col:
            return
        early = sorted(col, key=lambda s: s.at)     # what place() consumes
        cand, dE = [], []
        p = np.zeros(MASK_PAIRS, dtype=np.int64)
        for k in range(1, min(len(early), 5) + 1):
            p = p | (self._bit[early[k - 1].sid].astype(np.int64) << (k - 1))
            idx = self._apx.get(k)
            if idx and m[idx].any():
                cand += idx
                dE.append(self._apx_err[k][:, p] << j)
        if m[IDX_DROP1]:
            late = sorted(col, key=lambda s: -s.at)[0]
            cand.append(IDX_DROP1)
            dE.append(-(self._bit[late.sid].astype(np.int64) << j)[None, :])
        if m[IDX_DROPALL]:
            cand.append(IDX_DROPALL)
            dE.append(-(np.sum([self._bit[s.sid] for s in col], axis=0,
                               dtype=np.int64) << j)[None, :])
        if cand:
            pm = self._pmred(self._E[None, :] + np.concatenate(dE))
            m[np.asarray(cand)[pm > lim]] = False

    def _sim_update(self, ncell):
        """Advance the per-pair bits and error after one place()."""
        t = self.t
        for c in t.cells[ncell:]:
            outs, err = _lut(c.spec)
            p = np.zeros(MASK_PAIRS, dtype=np.int64)
            for k, s in enumerate(c.ins):
                p |= self._bit[s.sid].astype(np.int64) << k
            for o, sg in zip(outs, c.outs):
                assert sg.sid == len(self._bit)
                self._bit.append(o[p])
            if c.spec.kind == "apx":
                self._E += err[p] << c.col
        for s in t.dropped[self._ndrop:]:
            self._E -= self._bit[s.sid].astype(np.int64) << s.col
        self._ndrop = len(t.dropped)
        self._pm = float(self._pmred(self._E[None, :])[0])

    def _extra_err(self, i):
        a = ACTIONS[i]
        j = self.t.j
        if a.kind == "apx":
            return float(_mean_abs_err(a)) * (2.0 ** j)
        if i == IDX_DROP1:
            return 0.5 * (2.0 ** j)
        if i == IDX_DROPALL:
            return 0.5 * self.t.height(j) * (2.0 ** j)
        return 0.0

    def _denom(self):
        """The NMED normaliser (2**n - 1)**2."""
        return float((2 ** self.n - 1) ** 2)

    def set_kappa(self, k):
        """Online estimate of MRED/NMED, used to express the committed-error
        bound in the same units as the MRED budget.  Calibrating it from
        finished episodes removes the need to model how the input distribution
        of each cell differs from uniform."""
        self.kappa = float(np.clip(k, 1.0, 5000.0))

    # -- transition ---------------------------------------------------------
    def step(self, a):
        ncell = len(self.t.cells)
        self.t.place(ACTIONS[a])
        if self.mask_mode == "sim":
            self._sim_update(ncell)
        self.actions.append(int(a))
        self.steps += 1
        return self.obs(), self.done()

    # -- terminal products --------------------------------------------------
    def evaluate(self):
        self.t.finish_exact()
        if self.mask_mode == "sim":
            A, B, w = self._term
            return metrics(self.t, A, B, w=w)
        return metrics(self.t, self.A, self.B)

    def verilog(self, K, top="mult"):
        self.t.finish_exact()
        return emit_verilog(self.t, K=K, top=top)

    def cell_histogram(self):
        h = np.zeros(N_ACTIONS, dtype=np.int32)
        for c in self.t.cells:
            h[ACTIONS.index(c.spec)] += 1
        return h


def rollout_greedy(env, q, policy_fn):
    """Utility used by search baselines: run one episode with a callable that
    maps (obs, mask) -> action index."""
    env.reset(q)
    while not env.done():
        m = env.mask()
        a = policy_fn(env.obs(), m)
        env.step(a)
    return env
