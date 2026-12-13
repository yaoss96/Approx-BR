"""Application quality (blend, blur) of the answers of the revised protocol:
per seed and query, the cheapest candidate that meets its budget on all
operand pairs (designs already measured are skipped by the cache).

    python apps_lists_topk.py <run_fmt> [tag]     e.g. sim08_s{} m125k8
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401,E402

R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import tcad_data as TD  # noqa: E402

run_fmt = sys.argv[1]
tag = sys.argv[2] if len(sys.argv) > 2 else "m125k8"
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                   "apps_lists")
os.makedirs(out, exist_ok=True)
items = []
for s in (0, 1, 2):
    for p in ("ADP", "PDP"):
        sfx = "" if p == "ADP" else "_pdp"
        res = f"results/tcad/{run_fmt.format(s)}_{tag}{sfx}.json"
        ddir = f"runs/tcad/{run_fmt.format(s)}/designs_{tag}{sfx}"
        if not os.path.exists(res):
            continue
        by_q = {}
        rep = res[:-len(".json")] + "_repair.json"
        for d in (TD.rows_designs(res, ddir, "rl", s) +
                  [d for d in TD.rows_designs(rep, ddir, "rl", s)
                   if d.get("repaired")]):
            if d.get("exhaustive") and d["MRED"] <= d["eps"]:
                by_q.setdefault(f"{d['eps']:.6e}", []).append(d)
        for c in by_q.values():
            a = min(c, key=lambda d: d["row"]["cost_real"])
            with open(os.path.join(ddir, a["row"]["netlist"])) as f:
                items.append(dict(src=f.read()))
name = os.path.join(out, f"topk_{run_fmt.format('x')}.json")
json.dump(items, open(name, "w"))
print(len(items), "designs", flush=True)
import run_apps_tcad  # noqa: E402
sys.argv = ["run_apps_tcad.py", name]
run_apps_tcad.main()
