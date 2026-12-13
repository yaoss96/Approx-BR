"""Partial-product matrix, compressor tree construction, Verilog emission and
an exact bit-parallel error simulator.

The tree is built by a single left-to-right pass over columns: a cell placed in
column j pushes carries into column j+1, and because columns are finalised in
increasing order every column sees all of its inputs before it is reduced.

Error model
-----------
Each cell conserves weighted value except for its own local error
``e = (2*carry + sum) - (number of 1s consumed)``.  Therefore

    P_approx - A*B = sum_cells 2**col(cell) * e_cell  +  K  -  sum_dropped 2**col * bit

which the simulator accumulates directly; the final carry-propagate adder never
has to be simulated.  ``K`` is a static compensation constant added in the CPA.
"""

from __future__ import annotations

import numpy as np

from cells import ACTIONS, ACTION_INDEX, CellSpec, _vname

UINT = np.uint64
WORD = 64


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

class Sig:
    """A one-bit signal in the tree."""
    __slots__ = ("sid", "col", "at", "name", "src")

    def __init__(self, sid, col, at, name, src=None):
        self.sid = sid      # unique id
        self.col = col      # binary weight 2**col
        self.at = at        # arrival time (ns, from the characterised library)
        self.name = name    # verilog net name
        self.src = src      # (cell_index, port) or ('pp', i, j)


class Cell:
    __slots__ = ("spec", "col", "ins", "outs", "idx")

    def __init__(self, idx, spec, col, ins):
        self.idx = idx
        self.spec = spec
        self.col = col
        self.ins = ins      # list[Sig]
        self.outs = []      # list[Sig]  (sum first, then carries)


class Tree:
    """A (partially) constructed compressor tree for an n x n multiplier."""

    def __init__(self, n, delays=None):
        self.n = n
        # columns 0 .. 2n-2 carry partial products; column 2n-1 exists so that
        # the carry out of the most significant PP column has a home.  A carry
        # leaving column 2n-1 is a genuine 2n-bit overflow, and discarding it
        # models exactly what the 2n-bit CPA does.
        self.ncol = 2 * n
        self.delays = delays or {}      # cell name -> (t_sum, t_carry) in ns
        self.sigs = []
        self.cells = []
        self.dropped = []               # list[Sig]
        self.cols = [[] for _ in range(self.ncol)]
        self._mk_pp()
        self.j = 0                      # active column
        self._skip_to_work()

    # -- construction -------------------------------------------------------
    def _new_sig(self, col, at, name, src):
        s = Sig(len(self.sigs), col, at, name, src)
        self.sigs.append(s)
        return s

    def _mk_pp(self):
        n = self.n
        for i in range(n):
            for k in range(n):
                col = i + k
                s = self._new_sig(col, 0.0, f"pp_{i}_{k}", ("pp", i, k))
                self.cols[col].append(s)

    # -- queries ------------------------------------------------------------
    def height(self, j):
        return len(self.cols[j])

    def done(self):
        return self.j >= self.ncol

    def legal_arities(self):
        """Set of arities placeable in the active column."""
        h = self.height(self.j)
        return {k for k in (2, 3, 4, 5) if h >= k}

    # -- transitions --------------------------------------------------------
    def _skip_to_work(self):
        while self.j < self.ncol and self.height(self.j) <= 2:
            self.j += 1

    def place(self, spec: CellSpec):
        """Place one cell (or perform a drop) in the active column."""
        j = self.j
        col = self.cols[j]
        if spec.kind == "drop1":
            col.sort(key=lambda s: -s.at)
            self.dropped.append(col.pop(0))
        elif spec.kind == "dropall":
            self.dropped.extend(col)
            self.cols[j] = []
        else:
            k = spec.arity
            col.sort(key=lambda s: s.at)         # consume earliest-arriving
            ins = col[:k]
            del col[:k]
            c = Cell(len(self.cells), spec, j, ins)
            t_in = max(s.at for s in ins)
            ts, tc = self.delays.get(spec.name, (1.0, 1.0))
            s_out = self._new_sig(j, t_in + ts, f"n{len(self.sigs)}",
                                  (c.idx, 0))
            c.outs.append(s_out)
            self.cols[j].append(s_out)
            for q in range(spec.n_carry):
                cs = self._new_sig(j + 1, t_in + tc, f"n{len(self.sigs)}",
                                   (c.idx, 1 + q))
                c.outs.append(cs)
                if j + 1 < self.ncol:
                    self.cols[j + 1].append(cs)
                else:                            # carry out of the MSB column
                    self.dropped.append(cs)
            self.cells.append(c)
        self._skip_to_work()

    def finish_exact(self):
        """Complete an unfinished tree using exact cells only.

        The episode-length cap can in principle stop a rollout before every
        column is down to two rows.  Emitting Verilog from such a tree would
        silently discard the extra rows, so the tree is always completed
        exactly first; this changes nothing for episodes that ended naturally.
        """
        ex = {a.arity: a for a in ACTIONS if a.kind == "exact"}
        guard = 0
        while not self.done() and guard < 10000:
            h = self.height(self.j)
            spec = ex[5] if h >= 5 else ex[3] if h >= 3 else ex[2]
            self.place(spec)
            guard += 1
        return self

    # -- final rows ---------------------------------------------------------
    def rows(self):
        """The <=2 remaining rows, as (col -> list of Sig)."""
        return self.cols

    def critical_path(self):
        return max([s.at for col in self.cols for s in col] or [0.0])

    def n_cells(self):
        return len(self.cells)


# ---------------------------------------------------------------------------
# Bit-parallel simulation
# ---------------------------------------------------------------------------

def _pack(bits):
    """bits: (N,) uint8 0/1 -> packed uint64 words."""
    return np.packbits(bits, bitorder="little").view(np.uint64)


def _unpack(words, n):
    return np.unpackbits(words.view(np.uint8), count=n, bitorder="little")


class TTEval:
    """Pre-compiled bit-parallel evaluator for one cell truth table."""

    __slots__ = ("k", "sum_terms", "car_terms", "err_terms", "spec")

    def __init__(self, spec: CellSpec):
        self.spec = spec
        self.k = spec.arity
        tt, err = spec.tt, spec.err
        nc = spec.n_carry
        self.sum_terms = [m for m in range(len(tt)) if tt[m] & 1]
        self.car_terms = [[m for m in range(len(tt)) if (tt[m] >> (1 + q)) & 1]
                          for q in range(nc)]
        vals = sorted({e for e in err if e != 0})
        self.err_terms = [(v, [m for m in range(len(err)) if err[m] == v])
                          for v in vals]


def _minterms(xs):
    """Given k packed input arrays, return the 2**k minterm masks, indexed so
    that mask[m] is true where the inputs spell m with xs[0] as the LSB."""
    cur = [~xs[0], xs[0]]
    for i in range(1, len(xs)):
        xi, nxi = xs[i], ~xs[i]
        cur = [m & nxi for m in cur] + [m & xi for m in cur]
    return cur


def _or_terms(masks, terms, nw):
    if not terms:
        return np.zeros(nw, dtype=UINT)
    acc = masks[terms[0]]
    for t in terms[1:]:
        acc = acc | masks[t]
    return acc


_TTCACHE = {}


def _tteval(spec):
    e = _TTCACHE.get(spec.name)
    if e is None:
        e = _TTCACHE[spec.name] = TTEval(spec)
    return e


def simulate(tree: Tree, A, B, want_activity=False):
    """Return (E, act) where E[p] = P_approx(A[p],B[p]) - A[p]*B[p] (int64).

    A, B are uint32 numpy arrays of identical length N (N multiple of 64).
    """
    n, N = tree.n, len(A)
    nw = N // WORD
    # -- partial products, packed ------------------------------------------
    abits = [_pack(((A >> i) & 1).astype(np.uint8)) for i in range(n)]
    bbits = [_pack(((B >> k) & 1).astype(np.uint8)) for k in range(n)]
    val = {}
    for i in range(n):
        for k in range(n):
            val[("pp", i, k)] = abits[i] & bbits[k]

    sigval = {}
    for s in tree.sigs:
        if s.src[0] == "pp":
            sigval[s.sid] = val[s.src]

    # -- error accumulation per column --------------------------------------
    colerr = {}                       # col -> int32 array (lazily created)
    toggles = {} if want_activity else None

    def add_err(col, v, mask):
        cnt = _unpack(mask, N).astype(np.int8)
        a = colerr.get(col)
        if a is None:
            colerr[col] = v * cnt.astype(np.int32)
        else:
            a += v * cnt

    for c in tree.cells:
        xs = [sigval[s.sid] for s in c.ins]
        sp = c.spec
        if sp.kind == "exact":
            if sp.arity == 2:
                s0 = xs[0] ^ xs[1]
                outs = [s0, xs[0] & xs[1]]
            elif sp.arity == 3:
                s0 = xs[0] ^ xs[1] ^ xs[2]
                cy = (xs[0] & xs[1]) | (xs[1] & xs[2]) | (xs[0] & xs[2])
                outs = [s0, cy]
            else:                                   # exact 4:2 == two FAs
                s1 = xs[0] ^ xs[1] ^ xs[2]
                c1 = (xs[0] & xs[1]) | (xs[1] & xs[2]) | (xs[0] & xs[2])
                s0 = s1 ^ xs[3] ^ xs[4]
                c2 = (s1 & xs[3]) | (xs[3] & xs[4]) | (s1 & xs[4])
                # Both carries leave into the same column, so only their sum is
                # arithmetically meaningful -- but their *identity* matters,
                # because a downstream approximate cell consumes individual
                # bits.  Emit them in the same thermometer form the generated
                # Verilog uses (c1+c2 -> c_lo=OR, c_hi=AND) so behavioural
                # model and netlist agree bit for bit.
                outs = [s0, c1 | c2, c1 & c2]
        else:
            ev = _tteval(sp)
            mk = _minterms(xs)
            outs = [_or_terms(mk, ev.sum_terms, nw)]
            for t in ev.car_terms:
                outs.append(_or_terms(mk, t, nw))
            for v, terms in ev.err_terms:
                add_err(c.col, v, _or_terms(mk, terms, nw))
        for o, sg in zip(outs, c.outs):
            sigval[sg.sid] = o
            if want_activity:
                toggles[sg.name] = o

    # -- dropped bits subtract their weight ---------------------------------
    for s in tree.dropped:
        add_err(s.col, -1, sigval[s.sid])

    E = np.zeros(N, dtype=np.int64)
    for col, arr in colerr.items():
        E += arr.astype(np.int64) << np.int64(col)
    return E, sigval


def _wrap(E, prod, n):
    """Apply the 2n-bit CPA wraparound.

    The emitted hardware computes P = (row0 + row1 + K) mod 2**(2n).  Ignoring
    that is not a harmless simplification: a compensation constant that drives
    a small product negative wraps to a huge value in silicon, and a simulator
    that keeps arbitrary precision would report a tiny error where the real
    circuit is catastrophically wrong.
    """
    m = 1 << (2 * n)
    return ((prod + E) & (m - 1)) - prod


def compensation(tree: Tree, A, B):
    """Static constant K that unbiases the design (added inside the CPA)."""
    E, _ = simulate(tree, A, B)
    return int(round(-E.mean()))


def metrics(tree: Tree, A, B, K=None, w=None):
    """Exact NMED / MRED / ER over the supplied input pairs.

    With importance weights w (uniform-operand probability over sampling
    probability of each pair, see mixture_pairs), every mean is the
    corresponding expectation over uniform operands."""
    E0, _ = simulate(tree, A, B)
    n = tree.n
    prod = A.astype(np.int64) * B.astype(np.int64)
    if w is None:
        mean = np.mean
    else:
        def mean(v):
            return float(v @ w) / len(w)
    if K is None:
        # candidates: no compensation, and the bias-cancelling constant; the
        # wraparound above means the unbiased choice is not always the best.
        cands = {0, int(round(-mean(E0)))}
        K, best = 0, None
        for c in cands:
            e = mean(np.abs(_wrap(E0 + c, prod, n)))
            if best is None or e < best:
                best, K = e, c
    E = _wrap(E0 + K, prod, n)
    ae = np.abs(E)
    # Relative error is undefined when the exact product is zero; the standard
    # convention in this literature is to exclude those pairs from MRED.  The
    # Verilator harness used for the baselines applies the identical rule.
    nz = prod != 0
    if w is None:
        mred = float((ae[nz] / prod[nz]).mean()) if nz.any() else 0.0
    else:
        p_nz = (1.0 - 2.0 ** -n) ** 2           # uniform P(A*B != 0)
        mred = float(ae[nz] / prod[nz] @ w[nz]) / len(w) / p_nz
    return dict(
        K=K,
        NMED=float(mean(ae)) / float((2 ** n - 1) ** 2),
        MRED=mred,
        ER=float(mean((E != 0).astype(np.float64))),
        MED=float(mean(ae)),
        max_abs_err=int(ae.max()),
        bias=float(mean(E)) / float((2 ** n - 1) ** 2),
        n_rel=int(nz.sum()),
    )


def mixture_pairs(n, N, seed):
    """Operand pairs for low-variance error estimates over uniform operands:
    half uniform, half log-uniform (P(a) ~ 1/a), which samples the small
    products that dominate MRED.  Returns (A, B, w) with the importance
    weights w = p_uniform / p_mixture, bounded by 2 (defensive mixture)."""
    g = np.random.default_rng(seed)
    L = n * np.log(2.0)

    def log_uniform(k):
        a = np.floor(np.exp(g.uniform(0.0, L, k))).astype(np.int64)
        return np.clip(a, 1, (1 << n) - 1)

    def q(a):
        return np.where(a >= 1, np.log1p(1.0 / np.maximum(a, 1)) / L, 0.0)

    h = N // 2
    A = np.concatenate([g.integers(0, 1 << n, h, dtype=np.int64),
                        log_uniform(N - h)])
    B = np.concatenate([g.integers(0, 1 << n, h, dtype=np.int64),
                        log_uniform(N - h)])
    p = 2.0 ** -n
    w = p * p / (0.5 * p * p + 0.5 * q(A) * q(B))
    return A.astype(np.uint32), B.astype(np.uint32), w


# ---------------------------------------------------------------------------
# Verilog emission
# ---------------------------------------------------------------------------

def emit_verilog(tree: Tree, K=0, top="mult"):
    n, ncol = tree.n, tree.ncol
    L = [f"module {top}(A, B, P);",
         f"  input [{n-1}:0] A;", f"  input [{n-1}:0] B;",
         f"  output [{2*n-1}:0] P;"]
    for i in range(n):
        for k in range(n):
            L.append(f"  wire pp_{i}_{k} = A[{i}] & B[{k}];")
    for s in tree.sigs:
        if s.src[0] != "pp":
            L.append(f"  wire {s.name};")
    for c in tree.cells:
        ins = ", ".join(s.name for s in c.ins)
        if c.spec.n_carry > 1:
            outs = f"{c.outs[0].name}, {{{', '.join(o.name for o in c.outs[:0:-1])}}}"
        else:
            outs = f"{c.outs[0].name}, {c.outs[1].name}"
        L.append(f"  cell_{_vname(c.spec.name)} u{c.idx}({ins}, {outs});")
    # final two rows + compensation constant -> exact CPA
    r0, r1 = [], []
    for j in range(ncol):
        col = sorted(tree.cols[j], key=lambda s: s.at)
        r0.append(col[0].name if len(col) > 0 else "1'b0")
        r1.append(col[1].name if len(col) > 1 else "1'b0")
    L.append(f"  wire [{ncol-1}:0] row0 = {{{', '.join(reversed(r0))}}};")
    L.append(f"  wire [{ncol-1}:0] row1 = {{{', '.join(reversed(r1))}}};")
    kk = K & ((1 << (2 * n)) - 1)
    L.append(f"  assign P = row0 + row1 + {2*n}'d{kk};")
    L.append("endmodule")
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Reference builders
# ---------------------------------------------------------------------------

def build_uniform(n, cell_name, delays=None, drop_cols=0):
    """Greedy tree that uses one cell type everywhere (used for tests and for
    the single-cell baselines)."""
    t = Tree(n, delays)
    spec = ACTIONS[ACTION_INDEX[cell_name]]
    ex3 = ACTIONS[ACTION_INDEX["EX3:2"]]
    ex2 = ACTIONS[ACTION_INDEX["EX2:2"]]
    while not t.done():
        j = t.j
        if j < drop_cols:
            t.place(_DROPALL)
            continue
        h = t.height(j)
        if h >= spec.arity:
            t.place(spec)
        elif h >= 3:
            t.place(ex3)
        else:
            t.place(ex2)
    return t


_DROPALL = ACTIONS[ACTION_INDEX["DROPALL"]]
_DROP1 = ACTIONS[ACTION_INDEX["DROP1"]]
