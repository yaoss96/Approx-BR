"""OPACT (W. Xiao, C. Zhuo and W. Qian, "OPACT: Optimization of approximate
compressor tree for approximate multiplier," DATE 2022) in our environment.

OPACT allocates compressors to the columns of every stage of a Dadda-style
compressor tree by integer linear programming, co-optimizing area and error,
and then orders the connections of the allocated compressors by a second
mixed-integer program.  This module implements it with our cell library,
synthesis flow and error evaluation:

  * bit-count vectors V_i of the stages, V_0 that of the partial products,
        sum_c k_c x[i,j,c] <= V_i[j]                                (Eq. 15)
        V_{i+1}[j] = V_i[j] - sum_c (k_c - 1) x[i,j,c]
                     + sum_c x[i,j-1,c]                       (Eqs. 16-17)
        0 <= V_s[j] <= 2                                            (Eq. 18)
    and no cell in the most significant column                     (Eq. 12).
    Our cells emit a sum at column j and one carry at j+1, so a k-input cell
    lowers its column by k-1; the paper's approximate compressors emit both
    outputs at j, and the paper notes that the method adapts to cells with
    unequally weighted outputs.
  * error: the MED of every approximate cell for independent inputs that are
    1 with probability 1/4, weighted by 2^j and summed          (Eqs. 10-11).
  * mode AreaOpt: minimize the total cell area (our characterization; the
    paper uses synthesized cell areas as well) subject to a bound on D.
  * cells: exact half and full adders and every approximate 2:2, 3:2 and 4:2
    cell of our library (the paper: exact 2:2 and 3:2, approximate 3:2 and
    4:2).
  * connection order: the paper minimizes the MED estimated with input
    probabilities propagated through the tree (Eqs. 19-22) with Gurobi; here
    the same estimate is minimized column by column, stage by stage, by a
    greedy assignment and pairwise swaps.
Added for the comparison:
  * truncation of the t least significant columns as binary decisions of the
    same ILP, whose expected value enters D (t = 0 is OPACT as published,
    which does not truncate);
  * the number of stages s is swept (the paper fixes it to that of its
    reference designs);
  * every design also with the MED-optimal compensation constant, as for the
    floor and the rules (OPACT itself uses none).

    python run_opact.py --out results/tcad/opact.json [--pairs ...]

Rows have the format of run_rules.py (one per design; exhaustive metrics
come from run_exhaustive.py), meta holds the solve times.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

import synth
from cells import ACTIONS, _vname, library_verilog
from ppa import characterize
from run_eval import read_pairs

P_PP = 0.25                    # probability of a partial-product bit


def opact_cells():
    return [a for a in ACTIONS
            if a.kind in ("exact", "apx") and a.name != "EX4:2"]


def _rows(k, p):
    """probability of every input row of a k-input cell (x0 = LSB)"""
    idx = np.arange(1 << k)
    P = np.ones(1 << k)
    for i in range(k):
        P = P * np.where((idx >> i) & 1, p[i], 1.0 - p[i])
    return P


def cell_med(spec, p):
    if spec.kind == "exact":
        return 0.0
    return float(_rows(spec.arity, p) @ np.abs(np.asarray(spec.err)))


def cell_out(spec, p):
    """probabilities of the sum and the carry output"""
    P = _rows(spec.arity, p)
    tt = np.asarray(spec.tt)
    return float(P @ (tt & 1)), float(P @ (tt >> 1))


# ---------------------------------------------------------------------------
# compressor allocation (ILP, HiGHS)
# ---------------------------------------------------------------------------

def allocate(n, s, bound, cells, area, tmax=60.0, tcols=None, trunc=None):
    """AreaOpt with truncation: returns (counts[i][j] -> {cell index: k},
    t, D, status, seconds) or None if no feasible allocation was found.
    bound is in units of the MED (product LSBs); trunc fixes the number of
    truncated columns (None: the ILP decides; 0: OPACT as published)."""
    J = 2 * n
    tcols = J - 8 if tcols is None else tcols
    pp = [min(j + 1, 2 * n - 1 - j) if j <= 2 * n - 2 else 0
          for j in range(J)]
    C = len(cells)
    med = [cell_med(c, [P_PP] * c.arity) for c in cells]
    nx, nV = s * (J - 1) * C, (s + 1) * J

    def ix(i, j, c):
        return (i * (J - 1) + j) * C + c

    def iV(i, j):
        return nx + i * J + j

    def iz(j):
        return nx + nV + j
    N = nx + nV + tcols
    R, Cc, Vv, lo, hi = [], [], [], [], []
    r = 0

    def row(entries, l, u):
        nonlocal r
        for col, val in entries:
            R.append(r)
            Cc.append(col)
            Vv.append(val)
        lo.append(l)
        hi.append(u)
        r += 1
    # V_0: the partial products, without the truncated columns
    for j in range(J):
        e = [(iV(0, j), 1.0)] + ([(iz(j), float(pp[j]))] if j < tcols else [])
        row(e, pp[j], pp[j])
    for i in range(s):
        for j in range(J):
            # Eqs. (16)-(17)
            e = [(iV(i + 1, j), 1.0), (iV(i, j), -1.0)]
            if j < J - 1:
                e += [(ix(i, j, c), float(cells[c].arity - 1)) for c in range(C)]
            if j >= 1:
                e += [(ix(i, j - 1, c), -1.0) for c in range(C)]
            row(e, 0.0, 0.0)
            # Eq. (15)
            if j < J - 1:
                row([(ix(i, j, c), float(cells[c].arity)) for c in range(C)]
                    + [(iV(i, j), -1.0)], -np.inf, 0.0)
    # truncation of the t least significant columns
    for j in range(tcols - 1):
        row([(iz(j + 1), 1.0), (iz(j), -1.0)], -np.inf, 0.0)
    # Eqs. (10)-(11), plus the expected value of the truncated bits, scaled
    # by the bound so that the row is of order one
    e = [(ix(i, j, c), (2.0 ** j) * med[c] / bound)
         for i in range(s) for j in range(J - 1) for c in range(C) if med[c]]
    e += [(iz(j), (2.0 ** j) * pp[j] * P_PP / bound) for j in range(tcols)]
    row(e, -np.inf, 1.0)
    A = coo_matrix((Vv, (R, Cc)), shape=(r, N)).tocsr()
    obj = np.zeros(N)
    for i in range(s):
        for j in range(J - 1):
            for c in range(C):
                obj[ix(i, j, c)] = area[cells[c].name]
    lb, ub = np.zeros(N), np.full(N, np.inf)
    for j in range(J):
        ub[iV(s, j)] = 2.0                                       # Eq. (18)
    ub[nx + nV:] = 1.0
    if trunc is not None:
        for j in range(tcols):
            lb[iz(j)] = ub[iz(j)] = 1.0 if j < trunc else 0.0
    integ = np.zeros(N)
    integ[:nx] = 1
    integ[nx + nV:] = 1
    t0 = time.time()
    res = milp(obj, constraints=LinearConstraint(A, lo, hi), integrality=integ,
               bounds=Bounds(lb, ub),
               options=dict(time_limit=tmax, mip_rel_gap=1e-3, disp=False))
    dt = time.time() - t0
    if res.x is None:
        return None
    x = np.rint(res.x)
    counts = [[{c: int(x[ix(i, j, c)]) for c in range(C) if x[ix(i, j, c)] > 0}
               for j in range(J - 1)] for i in range(s)]
    t = int(sum(x[iz(j)] for j in range(tcols)))
    D = float(sum((2.0 ** j) * med[c] * x[ix(i, j, c)] for i in range(s)
                  for j in range(J - 1) for c in range(C))
              + sum((2.0 ** j) * pp[j] * P_PP for j in range(t)))
    return dict(counts=counts, t=t, D=D, status=int(res.status),
                seconds=dt, area_est=float(obj @ x))


# ---------------------------------------------------------------------------
# connection order and the netlist
# ---------------------------------------------------------------------------

class OpactTree:
    """A stage-by-stage compressor tree of arbitrary cells."""

    def __init__(self, n, trunc):
        self.n, self.ncol, self.trunc = n, 2 * n, trunc
        self.cols = [[] for _ in range(self.ncol)]
        self.prob = {}
        for i in range(n):
            for k in range(n):
                if i + k >= trunc:
                    nm = f"pp_{i}_{k}"
                    self.cols[i + k].append(nm)
                    self.prob[nm] = P_PP
        self.cells = []                 # (spec, ins, s, c)
        self.nsig = 0

    def _order(self, j, bits, specs):
        """Assign the bits of column j to the pins of its cells, minimizing
        the estimated MED of the column's approximate cells (OPACT's second
        program, solved greedily): approximate cells first take the bits
        least likely to be 1, then pairwise swaps that lower the estimate."""
        bits = sorted(bits, key=lambda b: self.prob[b])
        apx = sorted([sp for sp in specs if sp.kind == "apx"],
                     key=lambda sp: -cell_med(sp, [P_PP] * sp.arity))
        exa = [sp for sp in specs if sp.kind == "exact"]
        groups, k = [], 0
        for sp in apx + exa:
            groups.append([sp, bits[k:k + sp.arity]])
            k += sp.arity
        rest = bits[k:]

        def cost():
            return sum(cell_med(sp, [self.prob[b] for b in g])
                       for sp, g in groups if sp.kind == "apx")
        best = cost()
        slots = [(gi, pi) for gi, (sp, g) in enumerate(groups)
                 for pi in range(len(g))] + [(None, ri) for ri in range(len(rest))]
        for _ in range(4):
            improved = False
            for a in range(len(slots)):
                ga, pa = slots[a]
                if ga is None or groups[ga][0].kind != "apx":
                    continue
                for b in range(len(slots)):
                    if a == b:
                        continue
                    gb, pb = slots[b]
                    va = groups[ga][1][pa]
                    vb = groups[gb][1][pb] if gb is not None else rest[pb]
                    groups[ga][1][pa] = vb
                    if gb is None:
                        rest[pb] = va
                    else:
                        groups[gb][1][pb] = va
                    c2 = cost()
                    if c2 < best - 1e-15:
                        best, improved = c2, True
                    else:                               # undo
                        groups[ga][1][pa] = va
                        if gb is None:
                            rest[pb] = vb
                        else:
                            groups[gb][1][pb] = vb
            if not improved:
                break
        return groups, rest

    def stage(self, alloc, cells):
        nxt = [[] for _ in range(self.ncol)]
        for j in range(self.ncol):
            specs = [cells[c] for c, k in (alloc[j].items() if j < len(alloc)
                                           else []) for _ in range(k)]
            groups, rest = self._order(j, list(self.cols[j]), specs)
            for sp, ins in groups:
                s_, c_ = f"n{self.nsig}", f"n{self.nsig + 1}"
                self.nsig += 2
                self.cells.append((sp, ins, s_, c_))
                ps, pc = cell_out(sp, [self.prob[b] for b in ins])
                self.prob[s_], self.prob[c_] = ps, pc
                nxt[j].append(s_)
                if j + 1 < self.ncol:
                    nxt[j + 1].append(c_)
            nxt[j].extend(rest)
        self.cols = nxt

    def verilog(self, K=0, top="mult"):
        n, ncol = self.n, self.ncol
        L = [f"module {top}(A, B, P);",
             f"  input [{n-1}:0] A;", f"  input [{n-1}:0] B;",
             f"  output [{2*n-1}:0] P;"]
        for i in range(n):
            for k in range(n):
                if i + k >= self.trunc:
                    L.append(f"  wire pp_{i}_{k} = A[{i}] & B[{k}];")
        for q in range(self.nsig):
            L.append(f"  wire n{q};")
        for u, (sp, ins, s_, c_) in enumerate(self.cells):
            L.append(f"  cell_{_vname(sp.name)} u{u}({', '.join(ins)}, {s_}, {c_});")
        r0 = [col[0] if len(col) > 0 else "1'b0" for col in self.cols]
        r1 = [col[1] if len(col) > 1 else "1'b0" for col in self.cols]
        L.append(f"  wire [{ncol-1}:0] row0 = {{{', '.join(reversed(r0))}}};")
        L.append(f"  wire [{ncol-1}:0] row1 = {{{', '.join(reversed(r1))}}};")
        kk = K & ((1 << ncol) - 1)
        L.append(f"  assign P = row0 + row1 + {ncol}'d{kk};")
        L.append("endmodule")
        return "\n".join(L)

    def evaluate(self, A, B, K=0, chunk=1 << 20):
        A = np.asarray(A, dtype=np.uint64)
        B = np.asarray(B, dtype=np.uint64)
        out = np.empty_like(A)
        mask = np.uint64((1 << self.ncol) - 1)
        kk = np.uint64(K & ((1 << self.ncol) - 1))
        for lo in range(0, len(A), chunk):
            a, b = A[lo:lo + chunk], B[lo:lo + chunk]
            ab = [((a >> np.uint64(i)) & np.uint64(1)).astype(np.uint8)
                  for i in range(self.n)]
            bb = [((b >> np.uint64(k)) & np.uint64(1)).astype(np.uint8)
                  for k in range(self.n)]
            v = {f"pp_{i}_{k}": ab[i] & bb[k] for i in range(self.n)
                 for k in range(self.n) if i + k >= self.trunc}
            for sp, ins, s_, c_ in self.cells:
                idx = np.zeros(len(a), dtype=np.int64)
                for q, x in enumerate(ins):
                    idx |= v[x].astype(np.int64) << q
                val = np.asarray(sp.tt, dtype=np.uint8)[idx]
                v[s_] = val & np.uint8(1)
                v[c_] = val >> np.uint8(1)
            acc = np.zeros(len(a), dtype=np.uint64)
            for j, col in enumerate(self.cols):
                for x in col[:2]:
                    acc += v[x].astype(np.uint64) << np.uint64(j)
            out[lo:lo + chunk] = (acc + kk) & mask
        return out


def build_tree(n, sol, cells):
    t = OpactTree(n, sol["t"])
    for alloc in sol["counts"]:
        t.stage(alloc, cells)
    assert max(len(c) for c in t.cols) <= 2, [len(c) for c in t.cols]
    return t


def metrics_of(P, A, B, n):
    exact = A.astype(np.int64) * B.astype(np.int64)
    e = P.astype(np.int64) - exact
    nz = exact != 0
    return dict(MRED=float(np.mean(np.abs(e[nz]) / exact[nz])),
                NMED=float(np.mean(np.abs(e))) / float((2 ** n - 1) ** 2),
                bias=float(np.mean(e)))


def best_K(t, A, B):
    """static compensation in {0, -E[e]} minimizing MED after the 2n-bit
    wraparound, as exact_trees.best_K"""
    P0 = t.evaluate(A, B, 0)
    exact = A.astype(np.int64) * B.astype(np.int64)
    K = int(round(-float(np.mean(P0.astype(np.int64) - exact))))
    mask = np.uint64((1 << t.ncol) - 1)
    P = (P0 + np.uint64(K & ((1 << t.ncol) - 1))) & mask
    if np.mean(np.abs(P.astype(np.int64) - exact)) < \
            np.mean(np.abs(P0.astype(np.int64) - exact)):
        return K
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pairs", default="/opt/aprl/pairs_eval.bin")
    ap.add_argument("--stages", default="3,4,5,6")
    ap.add_argument("--nmed-lo", type=float, default=1e-6,
                    help="smallest bound on OPACT's MED estimate, as NMED")
    ap.add_argument("--nmed-hi", type=float, default=0.05)
    ap.add_argument("--nbound", type=int, default=16)
    ap.add_argument("--trunc", default="free,0,8,12,16",
                    help="truncated columns: 'free' lets the ILP decide, 0 is "
                         "OPACT as published")
    ap.add_argument("--tmax", type=float, default=60.0,
                    help="time limit of one ILP solve (s)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0,
                    help="only the first N solves (testing)")
    a = ap.parse_args()

    n = a.n
    char = characterize()
    area = {k: v["area"] for k, v in char.items()}
    cells = opact_cells()
    A, B = read_pairs(a.pairs)
    A, B = A[:1 << 20].astype(np.uint64), B[:1 << 20].astype(np.uint64)
    lib = library_verilog()
    vdir = os.path.splitext(a.out)[0] + "_designs"
    os.makedirs(vdir, exist_ok=True)
    scale = float((2 ** n - 1) ** 2)
    bounds = np.logspace(np.log10(a.nmed_lo), np.log10(a.nmed_hi), a.nbound)
    truncs = [None if x == "free" else int(x) for x in a.trunc.split(",")]
    todo = [(s, b, tr) for tr in truncs for s in map(int, a.stages.split(","))
            for b in bounds]
    if a.limit:
        todo = todo[:a.limit]
    t0 = time.time()
    solves, jobs, seen = [], [], set()
    for s, b, tr in todo:
        sol = allocate(n, s, b * scale, cells, area, a.tmax, trunc=tr)
        rec = dict(stages=s, nmed_bound=float(b), trunc=tr,
                   status=None if sol is None else sol["status"],
                   seconds=None if sol is None else sol["seconds"])
        solves.append(rec)
        if sol is None:
            print(f"  s={s} bound={b:.2e} trunc={tr}: no allocation",
                  flush=True)
            continue
        tree = build_tree(n, sol, cells)
        P0 = tree.evaluate(A, B, 0)
        Kb = best_K(tree, A, B)
        for K in dict.fromkeys((0, Kb)):
            v = lib + "\n" + tree.verilog(K=K)
            if v in seen:
                continue
            seen.add(v)
            m = metrics_of((P0 + np.uint64(K & ((1 << 2 * n) - 1)))
                           & np.uint64((1 << 2 * n) - 1), A, B, n)
            tag = f"opact_s{s}_b{len(solves) - 1:03d}" + ("_K0" if K != Kb else "")
            with open(os.path.join(vdir, tag + ".v"), "w") as f:
                f.write(v)
            hist = {}
            for sp, *_ in tree.cells:
                hist[sp.name] = hist.get(sp.name, 0) + 1
            jobs.append((tag, v, dict(
                pref="opact", eps=m["MRED"], stages=s, nmed_bound=float(b),
                trunc_mode="free" if tr is None else tr,
                t=sol["t"], K=K, D_est=sol["D"] / scale,
                area_est=sol["area_est"], cells=len(tree.cells), hist=hist,
                sampled_MRED=m["MRED"], sampled_NMED=m["NMED"],
                solve_seconds=sol["seconds"], status=sol["status"],
                netlist=tag + ".v")))
        print(f"  s={s} bound={b:.2e} trunc={tr}: t={sol['t']} "
              f"cells={len(tree.cells)} "
              f"D/est={sol['D'] / scale:.2e} sampled MRED="
              f"{100 * metrics_of(P0, A, B, n)['MRED']:.4f}% "
              f"({sol['seconds']:.0f}s, status {sol['status']})", flush=True)
    t_alloc = time.time() - t0

    def run(job):
        tag, v, row = job
        t1 = time.time()
        real = synth.synth(v, tag=tag)
        row.update(area=real["area"], delay=real["delay"],
                   power=real["p_total"], adp=real["adp"], pdp=real["pdp"],
                   synth_seconds=time.time() - t1)
        print(f"  {tag:24s} MRED={100 * row['sampled_MRED']:8.4f}% "
              f"ADP={real['adp']:8.1f}", flush=True)
        return row

    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as pool:
        rows = list(pool.map(run, jobs))
    with open(a.out, "w") as f:
        json.dump(dict(meta=dict(n=n, solves=solves, seconds=time.time() - t0,
                                 alloc_seconds=t_alloc, tmax=a.tmax),
                       rows=rows), f, indent=1)
    print(f"{len(rows)} designs from {len(solves)} solves in "
          f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
