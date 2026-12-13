"""Re-synthesise the paper's exact reference and one stored Approx-RL netlist
with the tools available here, to check that the flow is reproduced."""
import os, sys, json
sys.path.insert(0, os.environ["APRL_SRC"])
import synth
from ppa import characterize, delay_table
from tree import build_uniform, emit_verilog
from cells import library_verilog

delays = delay_table(characterize())
t = build_uniform(16, "EX4:2", delays)
ref = synth.synth(library_verilog() + "\n" + emit_verilog(t, K=0), tag="exact")
print("ref  area=%.1f delay=%.4f power=%.4f mW  (paper: 2180.7 / 2.2656 / 19.2743)"
      % (ref["area"], ref["delay"], ref["p_total"] * 1e3))
v = open(os.path.join(os.environ["APRL_SRC"], "results/verilog/aprl_ADP_5.000e-04.v")).read()
r = synth.synth(v, tag="aprl")
print("aprl area=%.1f delay=%.4f power=%.4f mW  (paper: 1493.3 / 1.0909 / 10.4119)"
      % (r["area"], r["delay"], r["p_total"] * 1e3))
