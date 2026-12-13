"""Designs of one search family whose power is simulated, selected as for
the policy and the rules: those on the front in (exhaustive MRED,
vectorless power) or within 10% of it, and those on the front in
(exhaustive MRED, ADP).  Writes the row subset to results/tcad/glpsel/ and
prints the argument of run_glp_win.py rows.

    python glp_select_family.py <name>      e.g. opact
"""
import json
import os
import sys

R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import tcad_data as TD  # noqa: E402

name = sys.argv[1]
TOL = 1.10
ds = [d for d in TD.search_designs(name, name) if d.get("exhaustive")]


def front(ds, cost):
    out, best = [], float("inf")
    for d in sorted(ds, key=lambda d: (d["MRED"], cost(d))):
        best = min(best, cost(d))
        out.append((d, cost(d) / best))
    return out


sel = {}
for d, ratio in front(ds, lambda d: d["p_vl_synth"]):
    if ratio <= TOL:
        sel[id(d)] = d
for d, ratio in front(ds, lambda d: d["adp"]):
    if ratio <= 1.0 + 1e-9:
        sel[id(d)] = d
os.makedirs("results/tcad/glpsel", exist_ok=True)
out = f"results/tcad/glpsel/{name}.json"
json.dump([d["row"] for d in ds if id(d) in sel], open(out, "w"), indent=1)
print(f"# {len(sel)} of {len(ds)}", file=sys.stderr)
print(f"{out}@results/tcad/{name}_designs")
