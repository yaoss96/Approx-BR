"""Fifth application list: the designs of the final configuration (simulated
mask, slack 0.8)."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import tcad_data as TD
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "apps_lists")
items = []
for s in (0, 1, 2):
    for sub in ("designs", "designs_verified"):
        for p in sorted(glob.glob(os.path.join(TD.HERE, "runs", "tcad", f"sim08_s{s}", sub, "*.v"))):
            items.append(dict(src=open(p).read()))
json.dump(items, open(os.path.join(out, "sim08.json"), "w"))
print(len(items), "designs")
import run_apps_tcad
sys.argv = ["run_apps_tcad.py", os.path.join(out, "sim08.json")]
run_apps_tcad.main()
