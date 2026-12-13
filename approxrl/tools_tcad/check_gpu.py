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
t0 = time.time()
g = exhaustive_gpu.aig_error_gpu(aag, amap, n=16)
print("GPU %.1fs" % (time.time() - t0), {k: g[k] for k in ("MRED", "NMED", "ER", "WCE", "bias", "over", "npairs")})
print("C   (earlier run): MRED 0.00044694860013941 NMED 1.88235615407494e-06 WCE 85461 bias -5.588105981852661e-09 over [55665084, 8405369, 1321152]")
t0 = time.time()
g15 = exhaustive_gpu.aig_error_gpu(aag, amap, n=16, nb=15)
c15 = exhaustive._run(exhaustive.emit_c_aig(aag, amap, 16, 15), None, 6)
print("P2 GPU vs C (%.1fs):" % (time.time() - t0))
for k in ("MRED", "NMED", "ER", "WCE", "bias", "npairs"):
    print("  ", k, g15[k], c15[k])
print("   hist equal:", g15["hist"] == c15["hist"], "over:", g15["over"], c15["over"])
