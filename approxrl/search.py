"""Random-search and genetic-algorithm baselines inside our own environment.

These isolate the contribution of *learning* from the contribution of the
action space: they explore exactly the same design space with the same
evaluator, but must be re-run from scratch for every new error budget.

Genome
------
One gene per column: the cell type preferred in that column, plus a per-column
drop flag.  When the preferred cell is not legal the largest legal exact cell is
used instead.  This is a compact and expressive encoding of a heterogeneous
compressor tree.
"""

from __future__ import annotations

import numpy as np

from cells import ACTIONS, ARITY, CELL_ACTIONS, IDX_DROPALL, IDX_DROP1
from env import TreeEnv, Query

EXACT_BY_ARITY = {a.arity: i for i, a in enumerate(ACTIONS)
                  if a.kind == "exact"}


def decode(env: TreeEnv, genome):
    """Run one episode driven by `genome` (len = 2*ncol: cell gene, drop gene)."""
    ncol = env.t.ncol
    cell_gene = genome[:ncol]
    drop_gene = genome[ncol:]
    while not env.done():
        j = env.t.j
        m = env.mask()
        a = None
        if drop_gene[j] and m[IDX_DROPALL]:
            a = IDX_DROPALL
        else:
            g = int(cell_gene[j]) % len(CELL_ACTIONS)
            cand = CELL_ACTIONS[g]
            if m[cand]:
                a = cand
            else:
                h = env.t.height(j)
                for k in (5, 4, 3, 2):
                    i = EXACT_BY_ARITY.get(k)
                    if i is not None and m[i]:
                        a = i
                        break
        if a is None:
            legal = np.flatnonzero(m)
            a = int(legal[0])
        env.step(a)
    return env


def random_genome(rng, ncol, p_drop=0.25):
    return np.concatenate([
        rng.integers(0, len(CELL_ACTIONS), ncol),
        (rng.random(ncol) < p_drop).astype(np.int64)])


EXACT_GENES = [g for g, i in enumerate(CELL_ACTIONS)
               if ACTIONS[i].kind == "exact"]


def biased_genome(rng, ncol):
    """A genome biased towards exact cells and few drops.  Without budget
    pruning, uniformly random genomes are almost all far above any useful
    error budget, which would handicap a search at tight budgets."""
    g = random_genome(rng, ncol, p_drop=0.05)
    pick_exact = rng.random(ncol) < 0.8
    g[:ncol][pick_exact] = rng.choice(EXACT_GENES, int(pick_exact.sum()))
    return g


def evaluate(env, q, genome, ppa, cal, ref):
    env.reset(q)
    decode(env, genome)
    m = env.evaluate()
    feat, raw = ppa.features(env.t)
    est = cal.apply(feat, raw)
    p = np.array([est["area"] / ref["area"], est["delay"] / ref["delay"],
                  est["power"] / max(ref["p_total"], 1e-12)])
    cost = float(q.w @ p)
    feas = m["MRED"] <= q.eps and m["NMED"] <= q.delta
    return dict(cost=cost, feas=feas, m=m, est=est, p=p, feat=feat)


def run_random(env, q, ppa, cal, ref, budget, rng):
    best = None
    for _ in range(budget):
        g = random_genome(rng, env.t.ncol if env.t else 2 * env.n)
        r = evaluate(env, q, g, ppa, cal, ref)
        if r["feas"] and (best is None or r["cost"] < best["cost"]):
            best = dict(r, genome=g.tolist())
    return best


# ---------------------------------------------------------------------------
# NSGA-II: one multi-objective search whose archive answers every later query
# ---------------------------------------------------------------------------

def _dominates(a, b):
    return np.all(a <= b) and np.any(a < b)


def nondominated_sort(F):
    """Fronts of the objective matrix F (rows minimized), as index lists."""
    n = len(F)
    S = [[] for _ in range(n)]
    cnt = np.zeros(n, dtype=int)
    fronts = [[]]
    for p in range(n):
        for q in range(n):
            if p != q:
                if _dominates(F[p], F[q]):
                    S[p].append(q)
                elif _dominates(F[q], F[p]):
                    cnt[p] += 1
        if cnt[p] == 0:
            fronts[0].append(p)
    i = 0
    while fronts[i]:
        nxt = []
        for p in fronts[i]:
            for q in S[p]:
                cnt[q] -= 1
                if cnt[q] == 0:
                    nxt.append(q)
        i += 1
        fronts.append(nxt)
    return fronts[:-1]


def crowding(F, idx):
    d = np.zeros(len(idx))
    if len(idx) <= 2:
        return d + np.inf
    sub = F[idx]
    for k in range(F.shape[1]):
        o = np.argsort(sub[:, k])
        span = sub[o[-1], k] - sub[o[0], k]
        d[o[0]] = d[o[-1]] = np.inf
        if span > 0:
            d[o[1:-1]] += (sub[o[2:], k] - sub[o[:-2], k]) / span
    return d


def run_nsga2(env, ppa, cal, budget, rng, pop=64, pmut=0.15,
              synth_hook=None, on_generation=None, init=None):
    """Multi-objective search over (MRED, area, delay, power).

    Objectives use tier 1 for the error and the calibrated tier 2 for PPA;
    `synth_hook(env, m, feat)` lets the caller synthesize a fraction of the
    evaluated designs to recalibrate, as the policy's training does, and
    `on_generation()` is called once per generation (refit the calibrator
    there).  Every evaluated design is kept, so the caller can re-estimate the
    archive with the final calibration and extract its non-dominated set.
    `init` (genomes) replaces the first members of the initial population.
    """
    ncol = 2 * env.n
    free = Query(1.0, 1.0, [1 / 3, 1 / 3, 1 / 3])   # no budget pruning
    archive = []

    def objectives(ind):
        est = cal.apply(ind["feat"], ind["raw"])
        return np.array([ind["MRED"], est["area"], est["delay"],
                         est["power"]])

    def evaluate(g):
        env.reset(free)
        decode(env, g)
        m = env.evaluate()
        feat, raw = ppa.features(env.t)
        ind = dict(genome=np.array(g), MRED=m["MRED"], NMED=m["NMED"],
                   K=m["K"], feat=feat, raw=raw)
        archive.append(ind)
        if synth_hook is not None:
            synth_hook(env, m, feat)
        return ind

    # half of the initial population is biased towards exact cells
    init = [np.asarray(g) for g in (init or [])][:min(pop, budget)]
    P = [evaluate(g) for g in init]
    P += [evaluate(biased_genome(rng, ncol) if k % 2
                   else random_genome(rng, ncol))
          for k in range(len(P), min(pop, budget))]
    used = len(P)
    while used < budget:
        if on_generation is not None:
            on_generation()
        F = np.array([objectives(i) for i in P])
        rank = np.zeros(len(P), dtype=int)
        crowd = np.zeros(len(P))
        for r, fr in enumerate(nondominated_sort(F)):
            rank[fr] = r
            crowd[fr] = crowding(F, fr)

        def pick():
            a, b = rng.integers(0, len(P), 2)
            if rank[a] != rank[b]:
                return P[a] if rank[a] < rank[b] else P[b]
            return P[a] if crowd[a] >= crowd[b] else P[b]

        kids = []
        while len(kids) < pop and used < budget:
            a, b = pick()["genome"], pick()["genome"]
            mask = rng.random(len(a)) < 0.5
            c = np.where(mask, a, b).copy()
            mu = rng.random(len(c)) < pmut
            cell = mu & (np.arange(len(c)) < ncol)
            c[cell] = rng.integers(0, len(CELL_ACTIONS), int(cell.sum()))
            tail = mu & (np.arange(len(c)) >= ncol)
            c[tail] = 1 - c[tail]
            kids.append(evaluate(c))
            used += 1
        U = P + kids
        F = np.array([objectives(i) for i in U])
        nxt = []
        for fr in nondominated_sort(F):
            if len(nxt) + len(fr) <= pop:
                nxt.extend(fr)
            else:
                cd = crowding(F, fr)
                order = np.argsort(-cd)
                nxt.extend([fr[i] for i in order[:pop - len(nxt)]])
                break
        P = [U[i] for i in nxt]
    if on_generation is not None:
        on_generation()
    return archive


def run_ga(env, q, ppa, cal, ref, budget, rng, pop=24, elite=4, pmut=0.15,
           biased=False):
    ncol = 2 * env.n
    P = [biased_genome(rng, ncol) if biased and k % 2
         else random_genome(rng, ncol) for k in range(pop)]
    scored = []
    used = 0
    best = None
    while used < budget:
        scored = []
        for g in P:
            if used >= budget:
                break
            r = evaluate(env, q, g, ppa, cal, ref)
            used += 1
            # infeasible designs are ranked after every feasible one
            fit = r["cost"] if r["feas"] else 1e3 + max(
                0.0, r["m"]["MRED"] - q.eps) / q.eps
            scored.append((fit, g, r))
            if r["feas"] and (best is None or r["cost"] < best["cost"]):
                best = dict(r, genome=g.tolist())
        scored.sort(key=lambda t: t[0])
        keep = [g for _, g, _ in scored[:elite]]
        P = list(keep)
        while len(P) < pop:
            i, j = rng.integers(0, max(1, len(scored) // 2), 2)
            a, b = scored[i][1], scored[j][1]
            mask = rng.random(len(a)) < 0.5
            c = np.where(mask, a, b).copy()
            mu = rng.random(len(c)) < pmut
            c[mu & (np.arange(len(c)) < ncol)] = rng.integers(
                0, len(CELL_ACTIONS), int((mu & (np.arange(len(c)) < ncol)).sum()))
            tail = mu & (np.arange(len(c)) >= ncol)
            c[tail] = 1 - c[tail]
            P.append(c)
    return best
