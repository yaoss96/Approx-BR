"""P0 check 2.1: exact 16x16 references under the paper's flow and CPA."""
import os, sys, json
sys.path.insert(0, os.environ["APRL_SRC"])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import synth
from ppa import characterize, delay_table
from tree import build_uniform, emit_verilog
from cells import library_verilog
import exact_trees as et

lib = library_verilog()
delays = delay_table(characterize())
rng = np.random.default_rng(7)
A = rng.integers(0, 1 << 16, 1 << 16, dtype=np.uint64)
B = rng.integers(0, 1 << 16, 1 << 16, dtype=np.uint64)
out = {}
for name in ("EX4:2", "EX3:2"):
    t = build_uniform(16, name, delays)
    r = synth.synth(lib + "\n" + emit_verilog(t, K=0), tag="greedy_" + name)
    out[f"greedy {name}"] = dict(cells=t.n_cells(), model_cp=t.critical_path(), **r)
for kind in ("dadda", "wallace"):
    t = et.build(kind, 16)
    P = t.evaluate(A, B)
    assert np.array_equal(P, A * B), kind + " netlist model is not exact"
    r = synth.synth(lib + "\n" + t.verilog(K=0), tag=kind)
    out[kind] = dict(cells=len(t.cells), stages=t.depth(), **r)
for k, r in out.items():
    print(f"{k:14s} cells={r['cells']:4d} area={r['area']:7.1f} delay={r['delay']:.4f} "
          f"P={r['p_total']*1e3:7.3f}mW (sw {r['p_switching']*1e3:.3f} int {r['p_internal']*1e3:.3f}) "
          f"ADP={r['adp']:6.0f} PDP={r['pdp']:7.3f}"
          + (f" stages={r['stages']}" if 'stages' in r else f" model_cp={r['model_cp']:.3f}"))
json.dump(out, open(os.path.join(os.environ["SCR"], "wsl", "p0_exact.json"), "w"), indent=1)
