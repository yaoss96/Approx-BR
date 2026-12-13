"""Point designs carried over: the cheapest Nangate45 design (ADP, P1,
exhaustive MRED) of the rules and of each seed of the continued policies at
every budget of the 32-point grid, synthesized again in the current
technology (run through in_asap7.py).  An archive built in Nangate45 answers
an ASAP7 query this way.

    python in_asap7.py transfer_asap7.py results/tcad/asap7/transfer.json
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401,E402

R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import gen_tcad as G  # noqa: E402
import synth  # noqa: E402

out = sys.argv[1]
ddir = os.path.splitext(out)[0] + "_designs"
os.makedirs(ddir, exist_ok=True)
G.MAIN_RUN = "sim08c_s{}"
D = G.load_all()
fam, key = G.families(D, "P1")
picks = {}
for name in ["rules"] + [f"rl-s{s}" for s in G.SEEDS]:
    for e in G.GRID:
        ok = [d for d in fam[name] if d[key] <= e and d.get("vfile")]
        if ok:
            d = min(ok, key=lambda d: d["adp"])
            picks.setdefault((name, d["vfile"]), d)
jobs = []
for i, ((name, vf), d) in enumerate(sorted(picks.items())):
    tag = f"{name}_{i:03d}"
    shutil.copyfile(vf, os.path.join(ddir, tag + ".v"))
    jobs.append((tag, open(vf).read(), name, d))


def run(job):
    tag, src, name, d = job
    s = synth.synth(src, tag="asap7_" + tag)
    print(f"  {tag:16s} N45 ADP={d['adp']:8.1f}  ASAP7 ADP={s['adp']:7.2f}",
          flush=True)
    return dict(family=name, seed=d.get("seed"), pref=d.get("pref"),
                eps=d.get("eps"), adp_nangate45=d["adp"], area=s["area"],
                delay=s["delay"], power=s["p_total"], adp=s["adp"],
                pdp=s["pdp"], netlist=tag + ".v")


with ThreadPoolExecutor(max_workers=2) as pool:
    rows = list(pool.map(run, jobs))
json.dump(rows, open(out, "w"), indent=1)
print(len(rows), "designs carried over")
