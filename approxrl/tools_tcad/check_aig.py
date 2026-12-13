"""Cross-check: AIG path vs tree path on one RL design, then one library design."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa
import exhaustive
from env import TreeEnv, Query
from ppa import characterize, delay_table
from run_eval import read_pairs
from cells import library_verilog
from tree import emit_verilog
import numpy as np
design, pairs = sys.argv[1], sys.argv[2]
d = json.load(open(design))
A, B = read_pairs(pairs)
env = TreeEnv(16, delay_table(characterize()), (A[:1024], B[:1024]))
env.reset(Query(d["eps"], d["eps"], [0.5, 0.5, 0.0]))
for a in d["actions"]:
    env.step(a)
env.t.finish_exact()
v = library_verilog() + "\n" + emit_verilog(env.t, K=d["K"])
t0 = time.time()
r1 = exhaustive.aig_error(v, pairs=(A, B), threads=6)
r2 = exhaustive.exact_error(env.t, d["K"], pairs=(A, B), threads=6)
print("AIG vs tree on eval pairs (%.1fs):" % (time.time() - t0))
for k in ("MRED", "NMED", "ER", "WCE", "bias"):
    print(" ", k, r1[k], r2[k])
sys.path.insert(0, r"D:\0906论文工程备份\Approx-RL\approxrl")
import baselines as Bl, run_baselines as RB
ds = {x["name"]: x for x in Bl.all_designs()}
x = ds["BAM(HOR=0,VER=14)"]
src = "\n".join(open(s, encoding="utf-8", errors="replace").read() for s in x["srcs"]) + "\n" + RB.wrap(x)
incd = sorted({os.path.dirname(s) for s in x["srcs"]})
r3 = exhaustive.aig_error(src, incdirs=incd, pairs=(A, B), threads=6)
print("BAM(t14) on eval pairs: MRED", r3["MRED"], "NMED", r3["NMED"], "(baselines.json: 0.0589% expected)")
t0 = time.time()
r4 = exhaustive.aig_error(src, incdirs=incd, threads=6)
print("BAM(t14) exhaustive %.0fs: MRED %.6f%% NMED %.3e WCE %d" % (time.time() - t0, 100 * r4["MRED"], r4["NMED"], r4["WCE"]))
