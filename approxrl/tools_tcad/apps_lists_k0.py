"""Application list of the floor and rule designs after both were extended
with their uncompensated variants (designs already measured are skipped by
run_apps_tcad.py's cache)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import exact_trees as et
import tcad_data as TD
from cells import library_verilog
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps_lists")
items = []
for r in json.load(open(os.path.join(TD.RES, "p0_trunc.json"))):
    t = et.build(r["kind"], 16, trunc=r["trunc"])
    items.append(dict(src=library_verilog() + "\n" + t.verilog(K=r["K"])))
rows = json.load(open(os.path.join(TD.TC, "rules.json")))["rows"]
items += [dict(src=open(os.path.join(TD.TC, "rules_designs", r["netlist"])).read())
          for r in rows if r.get("netlist")]
json.dump(items, open(os.path.join(out, "k0.json"), "w"))
print(len(items), "designs")
import run_apps_tcad
sys.argv = ["run_apps_tcad.py", os.path.join(out, "k0.json")]
run_apps_tcad.main()
