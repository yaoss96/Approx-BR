"""Wall-clock time of the exhaustive verification of one design that a query
needs (AIG from the netlist, then the error on all 2^32 operand pairs of P1
on the GPU), measured without any cache so that no result is reused.

    python time_exh.py <name> <results.json@netlist_dir> [...]
        -> results/tcad/timing_exh.json[name] = {n, seconds (mean per design)}
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401,E402

R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import exhaustive  # noqa: E402
import exhaustive_gpu  # noqa: E402

name, args = sys.argv[1], sys.argv[2:]
times = []
for arg in args:
    path, _, ddir = arg.partition("@")
    data = json.load(open(path))
    rows = data["rows"] if isinstance(data, dict) else data
    for r in rows:
        vf = os.path.join(ddir, r.get("netlist") or "-")
        if not os.path.exists(vf):
            continue
        src = open(vf).read()
        t0 = time.time()
        aag, amap = exhaustive.aig_from_verilog(src, "mult", ())
        exhaustive_gpu.aig_error_jit(aag, amap, n=16, nb=16)
        times.append(time.time() - t0)
out = os.path.join("results", "tcad", "timing_exh.json")
res = json.load(open(out)) if os.path.exists(out) else {}
res[name] = dict(n=len(times), seconds=sum(times) / max(1, len(times)))
json.dump(res, open(out, "w"), indent=1)
print(name, res[name])
