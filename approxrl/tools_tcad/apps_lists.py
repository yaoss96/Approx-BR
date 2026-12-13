"""Write design lists ({src, incdirs}) for run_apps_tcad.py and run it."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import tcad_data as TD
import baselines as B, run_baselines as RB
from cells import library_verilog
import exact_trees as et
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps_lists")
os.makedirs(out, exist_ok=True)
items = []
for r in json.load(open(os.path.join(TD.RES, "p0_trunc.json"))):
    t = et.build(r["kind"], 16, trunc=r["trunc"])
    items.append(dict(src=library_verilog() + "\n" + t.verilog(K=r["K"])))
for kind in ("dadda", "wallace"):
    items.append(dict(src=library_verilog() + "\n" + et.build(kind, 16).verilog(K=0)))
info = {r["name"] + "|" + r["lib"]: r for r in json.load(open(os.path.join(TD.RES, "baselines.json")))}
for d in B.all_designs():
    r = info.get(d["name"] + "|" + d["lib"], {})
    if r.get("ok"):
        src = "\n".join(open(s, encoding="utf-8", errors="replace").read() for s in d["srcs"]) + "\n" + RB.wrap(d)
        items.append(dict(src=src, incdirs=sorted({os.path.dirname(s) for s in d["srcs"]})))
for s in (0, 1, 2):
    run = os.path.join(TD.HERE, "runs", "tcad", f"main_s{s}", "designs")
    for r in json.load(open(os.path.join(TD.TC, f"rl_s{s}.json"))):
        if r.get("netlist"):
            items.append(dict(src=open(os.path.join(run, r["netlist"])).read()))
json.dump(items, open(os.path.join(out, "base.json"), "w"))
print(len(items), "designs")
import run_apps_tcad
sys.argv = ["run_apps_tcad.py", os.path.join(out, "base.json")]
run_apps_tcad.main()
