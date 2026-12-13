import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa
import exhaustive, exhaustive_gpu
from env import TreeEnv, Query
from ppa import characterize, delay_table
from cells import library_verilog
from tree import emit_verilog
import numpy as np
d = json.load(open(sys.argv[1]))
env = TreeEnv(16, delay_table(characterize()), (np.zeros(64, np.uint32), np.zeros(64, np.uint32)))
env.reset(Query(d["eps"], d["eps"], [0.5, 0.5, 0.0]))
for a in d["actions"]:
    env.step(a)
env.t.finish_exact()
v = library_verilog() + "\n" + emit_verilog(env.t, K=d["K"])
aag, amap = exhaustive.aig_from_verilog(v)
for nb in (16, 15):
    t0 = time.time()
    g = exhaustive_gpu.aig_error_jit(aag, amap, n=16, nb=nb)
    t1 = time.time()
    g2 = exhaustive_gpu.aig_error_jit(aag, amap, n=16, nb=nb)
    print("nb=%d first %.1fs, cached %.1fs" % (nb, t1 - t0, time.time() - t1), {k: g[k] for k in ("MRED", "NMED", "ER", "WCE", "bias", "over")})
