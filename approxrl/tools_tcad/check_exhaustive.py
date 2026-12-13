import json, os, sys, time
import numpy as np
SRC = r"D:\0906论文工程备份\Approx-RL\approxrl"
sys.path.insert(0, SRC)
from env import TreeEnv, Query
from ppa import characterize, delay_table
from tree import metrics
from run_eval import read_pairs
import exhaustive

design, pairs = sys.argv[1], sys.argv[2]
d = json.load(open(design))
delays = delay_table(characterize())
A, B = read_pairs(pairs)
env = TreeEnv(16, delays, (A[:1024], B[:1024]))
env.reset(Query(d["eps"], d["eps"], [0.5, 0.5, 0.0]))
for a in d["actions"]:
    env.step(a)
t = env.t
py = metrics(t, A, B, K=d["K"])
t0 = time.time()
c = exhaustive.exact_error(t, d["K"], pairs=(A, B), threads=4)
print("pairs mode %.1fs" % (time.time() - t0))
for k in ("NMED", "MRED", "ER", "bias"):
    print(k, py[k], c[k], "rel.diff %.2e" % (abs(py[k] - c[k]) / max(abs(py[k]), 1e-30)))
print("WCE", py["max_abs_err"], c["WCE"], "MED", py["MED"], c["MED"])
t0 = time.time()
ex = exhaustive.exact_error(t, d["K"], threads=int(sys.argv[3]) if len(sys.argv) > 3 else 6)
print("exhaustive %.1fs:" % (time.time() - t0), {k: ex[k] for k in ("npairs", "MRED", "NMED", "ER", "WCE", "bias", "over")})
