"""After refactoring: C (pairs mode) and numpy products agree with Python."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa
import numpy as np
import exhaustive, exhaustive_gpu
from env import TreeEnv, Query
from ppa import characterize, delay_table
from cells import library_verilog
from tree import emit_verilog, metrics
from run_eval import read_pairs
d = json.load(open(sys.argv[1]))
A, B = read_pairs(sys.argv[2])
env = TreeEnv(16, delay_table(characterize()), (A[:64], B[:64]))
env.reset(Query(d["eps"], d["eps"], [0.5, 0.5, 0.0]))
for a in d["actions"]:
    env.step(a)
env.t.finish_exact()
v = library_verilog() + "\n" + emit_verilog(env.t, K=d["K"])
aag, amap = exhaustive.aig_from_verilog(v)
c = exhaustive._run(exhaustive.emit_c_aig(aag, amap, 16), (A, B), 4)
py = metrics(env.t, A, B, K=d["K"])
print("C pairs vs python MRED:", c["MRED"], py["MRED"], "WCE", c["WCE"], py["max_abs_err"])
P = exhaustive.aig_products(aag, amap, A[:100000], B[:100000])
from tree import simulate
E, _ = simulate(env.t, A[:100000 - 100000 % 64], B[:100000 - 100000 % 64])
ref = (A[:len(E)].astype(np.int64) * B[:len(E)].astype(np.int64) + E + d["K"]) & ((1 << 32) - 1)
print("numpy products equal:", bool(np.array_equal(P[:len(E)], ref)))
g = exhaustive_gpu.aig_error_jit(aag, amap, n=16, nb=15)
print("jit P2 MRED:", g["MRED"])
