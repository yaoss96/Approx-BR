"""Estimate the size of the compressor-tree design space against operand width.

The number of distinct trees is not a closed form: the legal action set at each
step depends on the heights the earlier actions produced.  We therefore use
Knuth's random-probe estimator, which walks a uniformly random path from the
root and multiplies the branching factor at every step.  That product is an
unbiased estimator of the number of leaves of the search tree; its variance is
large, so we report the median over many probes, which is what the figure
plots.  This is an estimate of the *action-sequence* count and therefore an
upper bound on the number of distinct netlists, since different sequences can
build the same tree.
"""

from __future__ import annotations

import json
import os

import numpy as np

from cells import ACTIONS, CELL_ACTIONS, ARITY, IDX_DROP1, IDX_DROPALL
from env import TreeEnv, Query

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
PAPER = os.path.join(os.path.dirname(HERE), "paper", "data")


def probe(n, rng, allowed=None):
    """One Knuth probe: log10 of the product of branching factors."""
    A = np.zeros(4, dtype=np.uint32)
    env = TreeEnv(n, {}, (A, A), rng, allowed=allowed, use_feas_mask=False)
    env.reset(Query(1.0, 1.0, [0.5, 0.5, 0.0]))
    acc, steps = 0.0, 0
    while not env.done():
        m = env.mask()
        k = int(m.sum())
        if k == 0:
            break
        acc += np.log10(k)
        cand = np.flatnonzero(m)
        env.step(int(cand[rng.integers(len(cand))]))
        steps += 1
    return acc, steps


def exact_only_mask():
    m = np.zeros(len(ACTIONS), dtype=bool)
    for i, a in enumerate(ACTIONS):
        if a.kind == "exact":
            m[i] = True
    return m


def main(widths=(6, 8, 12, 16), nprobe=400, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for n in widths:
        full = [probe(n, rng)[0] for _ in range(nprobe)]
        ex = [probe(n, rng, exact_only_mask())[0] for _ in range(nprobe)]
        _, steps = probe(n, rng)
        # the spread of the probes, and the unbiased (mean) estimate, which
        # a handful of very long-branching probes dominate
        top = max(full)
        rows.append(dict(n=n,
                         log10_full=float(np.median(full)),
                         log10_exact=float(np.median(ex)),
                         steps=int(steps), nprobe=nprobe,
                         pct_full=[float(v) for v in
                                   np.percentile(full, [5, 25, 75, 95])],
                         pct_exact=[float(v) for v in
                                    np.percentile(ex, [5, 25, 75, 95])],
                         log10_mean_full=float(
                             top + np.log10(np.mean(10.0 ** (np.array(full) - top))))))
        print(f"n={n:2d}  log10(|design space|) = {rows[-1]['log10_full']:7.1f}"
              f"   exact-cells-only = {rows[-1]['log10_exact']:6.1f}"
              f"   ~{steps} decisions")
    os.makedirs(OUT, exist_ok=True)
    json.dump(rows, open(os.path.join(OUT, "dspace.json"), "w"), indent=1)
    os.makedirs(PAPER, exist_ok=True)
    with open(os.path.join(PAPER, "dspace.dat"), "w") as f:
        f.write("n full exact\n")
        for r in rows:
            f.write(f"{r['n']} {r['log10_full']:.2f} {r['log10_exact']:.2f}\n")
    return rows


if __name__ == "__main__":
    main()
