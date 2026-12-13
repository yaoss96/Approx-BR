"""Fourth application list: the rule designs."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import tcad_data as TD
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps_lists")
rows = json.load(open(os.path.join(TD.TC, "rules.json")))["rows"]
items = [dict(src=open(os.path.join(TD.TC, "rules_designs", r["netlist"])).read())
         for r in rows if r.get("netlist")]
json.dump(items, open(os.path.join(out, "rules.json"), "w"))
print(len(items), "designs")
import run_apps_tcad
sys.argv = ["run_apps_tcad.py", os.path.join(out, "rules.json")]
run_apps_tcad.main()
