"""Candidates of the revised protocol whose power is simulated (as for the
rules, whose per-cell fronts were simulated): per seed, over both query
sets, the designs on the front in (exhaustive MRED, vectorless power) or
within 10% of it, those on the front in (exhaustive MRED, ADP), and every
answer.  Writes row subsets to results/tcad/glpsel/ and prints the
arguments of run_glp_win.py rows.

    python glp_select.py <run_fmt> [tag]     e.g. sim08_s{} m125k8
"""
import json
import os
import sys

R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import tcad_data as TD  # noqa: E402

run_fmt = sys.argv[1]
tag = sys.argv[2] if len(sys.argv) > 2 else "m125k8"
TOL = 1.10
os.makedirs("results/tcad/glpsel", exist_ok=True)
args, total = [], 0


def front(ds, cost):
    """designs not beaten by more than the tolerance in cost at <= MRED"""
    ds = sorted(ds, key=lambda d: (d["MRED"], cost(d)))
    out, best = [], float("inf")
    for d in ds:
        if cost(d) < best:
            best = cost(d)
        out.append((d, cost(d) / best))
    return out


for s in (0, 1, 2):
    sel = {}
    groups = {}
    for p in ("ADP", "PDP"):
        sfx = "" if p == "ADP" else "_pdp"
        res = f"results/tcad/{run_fmt.format(s)}_{tag}{sfx}.json"
        ddir = f"runs/tcad/{run_fmt.format(s)}/designs_{tag}{sfx}"
        if not os.path.exists(res):
            continue
        ds = [d for d in TD.rows_designs(res, ddir, "rl", s)
              if d.get("exhaustive")]
        for d in ds:
            d["_src"] = (res, ddir)
        groups[(res, ddir)] = ds
        # repaired answers (repair_fail.py), netlists relative to ddir
        rep = res[:-len(".json")] + "_repair.json"
        rd = [d for d in TD.rows_designs(rep, ddir, "rl", s)
              if d.get("repaired") and d.get("exhaustive")]
        if rd:
            groups[(rep, ddir)] = rd
    allds = [d for v in groups.values() for d in v]
    if not allds:
        continue
    for d, ratio in front(allds, lambda d: d["p_vl_synth"]):
        if ratio <= TOL:
            sel[id(d)] = d
    for d, ratio in front(allds, lambda d: d["adp"]):
        if ratio <= 1.0 + 1e-9:
            sel[id(d)] = d
    # the answers: cheapest candidate meeting its budget, per query
    by_q = {}
    for d in allds:
        by_q.setdefault((d["pref"], f"{d['eps']:.6e}"), []).append(d)
    for c in by_q.values():
        ok = [d for d in c if d["MRED"] <= d["eps"]]
        if ok:
            a = min(ok, key=lambda d: d["row"]["cost_real"])
            sel[id(a)] = a
    for (res, ddir), ds in groups.items():
        rows = [d["row"] for d in ds if id(d) in sel]
        out = os.path.join("results/tcad/glpsel", os.path.basename(res))
        with open(out, "w") as f:
            json.dump(rows, f, indent=1)
        total += len(rows)
        args.append(f"{out}@{ddir}")
        print(f"# seed {s} {os.path.basename(res)}: {len(rows)} of {len(ds)}",
              file=sys.stderr)
print(f"# {total} designs", file=sys.stderr)
print(" ".join(args))
