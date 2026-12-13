"""The 16-bit floor (exact and truncated Dadda and Wallace trees, with and
without the compensation constant: the designs of results/p0_trunc.json)
synthesized in the current technology (run through in_asap7.py).  The
netlists are written exactly as tcad_data.floor_designs builds them, so the
exhaustive metrics come from the same cache entries.

    python in_asap7.py floor_asap7.py results/tcad/asap7/floor.json
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401,E402

R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import exact_trees as et  # noqa: E402
import synth  # noqa: E402
from cells import library_verilog  # noqa: E402

out = sys.argv[1]
ddir = os.path.splitext(out)[0] + "_designs"
os.makedirs(ddir, exist_ok=True)
lib = library_verilog()
jobs = []
for r in json.load(open(os.path.join("results", "p0_trunc.json"))):
    t = et.build(r["kind"], 16, trunc=r["trunc"])
    src = lib + "\n" + t.verilog(K=r["K"])
    tag = f"{r['kind']}_t{r['trunc']}_K{r['K']}"
    with open(os.path.join(ddir, tag + ".v"), "w") as f:
        f.write(src)
    jobs.append((tag, src, r))


def run(job):
    tag, src, r = job
    s = synth.synth(src, tag="asap7_" + tag)
    print(f"  {tag:24s} ADP={s['adp']:8.2f}", flush=True)
    return dict(family="floor-" + r["kind"], kind=r["kind"], trunc=r["trunc"],
                K=r["K"], area=s["area"], delay=s["delay"], power=s["p_total"],
                adp=s["adp"], pdp=s["pdp"], netlist=tag + ".v")


with ThreadPoolExecutor(max_workers=2) as pool:
    rows = list(pool.map(run, jobs))
json.dump(rows, open(out, "w"), indent=1)
print(len(rows), "floor designs")
