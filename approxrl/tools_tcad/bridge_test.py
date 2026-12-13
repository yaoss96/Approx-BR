import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge, synth
from cells import library_verilog
import exact_trees as et
t0 = time.time()
r = synth.synth(library_verilog() + "\n" + et.build("dadda", 16).verilog(K=0), tag="dadda")
print("dadda via bridge:", round(r["area"], 1), round(r["delay"], 4), round(1e3 * r["p_total"], 3), "in %.1fs" % (time.time() - t0))
t0 = time.time()
r = synth.synth(library_verilog() + "\n" + et.build("wallace", 16, trunc=3).verilog(K=4), tag="wallace_t3")
print("wallace k=3 (new):", round(r["area"], 1), round(r["delay"], 4), "in %.1fs" % (time.time() - t0), winbridge.STATS)
