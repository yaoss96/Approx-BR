"""EvoApproxLib 16-bit unsigned multipliers as a baseline (revision plan 4.3).

    python run_evoapprox.py <dir with mul16u_*.v> results/tcad/evoapprox.json

The library is not redistributed here (MIT licence, see its repository); point
the script at a local copy of multiplers/16x16_unsigned/*/mul16u_*.v.  Every
circuit is wrapped as mult(A, B, P), synthesized with the identical flow, and
written to runs/tcad/evoapprox_designs so that run_exhaustive.py and
run_glpower.py process it like every other design (rows mode).
"""

from __future__ import annotations

import glob
import json
import os
import re
import sys

import synth

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    src_dir, out = sys.argv[1], sys.argv[2]
    ddir = os.path.join(HERE, "runs", "tcad", "evoapprox_designs")
    os.makedirs(ddir, exist_ok=True)
    rows = []
    for path in sorted(glob.glob(os.path.join(src_dir, "mul16u_*.v"))):
        with open(path, encoding="utf-8", errors="replace") as f:
            v = f.read()
        # the 16-bit circuits instantiate smaller ones: the top module is the
        # one named after the file
        top = os.path.splitext(os.path.basename(path))[0]
        assert re.search(r"\bmodule\s+" + top + r"\b", v), path
        src = (v + "\nmodule mult(A, B, P);\n  input [15:0] A; input [15:0] B; "
               f"output [31:0] P;\n  {top} u0(.A(A), .B(B), .O(P));\n"
               "endmodule\n")
        name = top + ".v"
        with open(os.path.join(ddir, name), "w") as f:
            f.write(src)
        r = synth.synth(src, tag=top)
        rows.append(dict(pref="evoapprox", eps=0.0, name=top, netlist=name,
                         area=r["area"], delay=r["delay"],
                         power=r["p_total"], adp=r["adp"], pdp=r["pdp"]))
        print(f"{top}: area={r['area']:.0f} delay={r['delay']:.3f}", flush=True)
    with open(out, "w") as f:
        json.dump(dict(meta=dict(source=src_dir), rows=rows), f, indent=1)


if __name__ == "__main__":
    main()
