"""Comparisons of the journal version: per-budget best designs, regret,
hypervolume, and constraint statistics.  All functions take design dicts from
tcad_data.py and use the exhaustive error metrics."""

from __future__ import annotations

import numpy as np

EPS_GRID = np.logspace(np.log10(5e-4), np.log10(1e-1), 32)

ADP = lambda d: d["adp"]                                    # noqa: E731
EOP = lambda d: d.get("e_op", np.inf)                       # noqa: E731


def usable(designs, key="MRED"):
    return [d for d in designs if d.get("exhaustive") and key in d]


def best(designs, eps, cost, key="MRED"):
    c = [cost(d) for d in designs if d[key] <= eps]
    c = [x for x in c if np.isfinite(x)]
    return min(c) if c else np.inf


def curve(designs, cost, grid=EPS_GRID, key="MRED"):
    return np.array([best(designs, e, cost, key) for e in grid])


def regret(curves):
    """curves: name -> array over the grid.  Regret against the best of all."""
    M = np.vstack(list(curves.values()))
    oracle = M.min(0)
    return {k: v / oracle - 1.0 for k, v in curves.items()}, oracle


def hypervolume(designs, cost, y_ref, lo=5e-4, hi=1e-1, key="MRED",
                npts=4000):
    """Area between y_ref and the best-cost staircase over log10 budget:
    the (log MRED, cost) hypervolume restricted to the budget range."""
    xs = np.logspace(np.log10(lo), np.log10(hi), npts)
    pts = sorted((d[key], cost(d)) for d in designs if np.isfinite(cost(d)))
    ys = np.full(npts, y_ref, dtype=float)
    run, j = np.inf, 0
    for i, x in enumerate(xs):
        while j < len(pts) and pts[j][0] <= x:
            run = min(run, pts[j][1])
            j += 1
        ys[i] = min(y_ref, run)
    dx = np.log10(hi) - np.log10(lo)
    return float(np.mean(y_ref - ys) * dx)


def nondominated(designs, cost, key="MRED"):
    pts = [(d[key], cost(d), d) for d in designs if np.isfinite(cost(d))]
    pts.sort(key=lambda t: (t[0], t[1]))
    out, run = [], np.inf
    for x, y, d in pts:
        if y < run:
            out.append(d)
            run = y
    return out
