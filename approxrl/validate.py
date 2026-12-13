"""Cross-validate the fast Python simulator against Verilator running the very
Verilog that is handed to synthesis.

This is the check that makes the in-loop reward trustworthy: the accumulated
local-error identity used by tree.simulate() must agree, bit for bit, with an
independent simulation of the emitted netlist.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

import numpy as np

from cells import library_verilog, ACTION_INDEX, ACTIONS
from tree import Tree, build_uniform, metrics, emit_verilog
import vsim

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
os.makedirs(OUT, exist_ok=True)


def read_pairs(path):
    a = np.fromfile(path, dtype=np.uint32)
    return a[0::2].copy(), a[1::2].copy()


def random_tree(n, rng, delays=None):
    """A tree built by uniformly random legal choices (exercises the whole
    action space, including mixed cells and drops)."""
    from cells import CELL_ACTIONS, IDX_DROP1, IDX_DROPALL, ARITY
    t = Tree(n, delays)
    while not t.done():
        h = t.height(t.j)
        cand = [i for i in CELL_ACTIONS if h >= ARITY[i]]
        if h > 0 and rng.random() < 0.10:
            cand += [IDX_DROP1] if rng.random() < 0.7 else [IDX_DROPALL]
        t.place(ACTIONS[int(rng.choice(cand))])
    return t


def main():
    pairs = sys.argv[1] if len(sys.argv) > 1 else "/opt/aprl/pairs_val.bin"
    n = 16
    N = 1 << 20
    if not os.path.exists(pairs):
        g = np.random.default_rng(777)
        A = g.integers(0, 1 << n, N, dtype=np.int64).astype(np.uint32)
        B = g.integers(0, 1 << n, N, dtype=np.int64).astype(np.uint32)
        vsim.write_pairs(A, B, pairs)
    A, B = read_pairs(pairs)
    print(f"validating on {len(A)} pairs from {pairs}")

    rng = np.random.default_rng(4242)
    cases = [("uniform EX4:2", build_uniform(n, "EX4:2")),
             ("uniform EX3:2", build_uniform(n, "EX3:2")),
             ("uniform AP42-A", build_uniform(n, "AP42-A")),
             ("uniform AP42-D", build_uniform(n, "AP42-D")),
             ("uniform A3-4", build_uniform(n, "A3-4")),
             ("uniform AP42-Akbar1", build_uniform(n, "AP42-Akbar1")),
             ("trunc EX3:2 drop6", build_uniform(n, "EX3:2", drop_cols=6)),
             ] + [(f"random tree #{i}", random_tree(n, rng)) for i in range(6)]

    rows = []
    lib = library_verilog()
    for name, t in cases:
        m = metrics(t, A, B)
        v = lib + "\n" + emit_verilog(t, K=m["K"])
        d = tempfile.mkdtemp(prefix="val_", dir=os.environ.get(
            "APRL_WORK", "/opt/aprl/work"))
        src = os.path.join(d, "design.v")
        with open(src, "w") as f:
            f.write(v)
        r = vsim.evaluate([src], "mult", n=n, pa="A", pb="B", pr="P",
                          pairs=pairs, use_cache=False)
        dn = abs(r["NMED"] - m["NMED"]) / max(m["NMED"], 1e-18)
        dm = abs(r["MRED"] - m["MRED"]) / max(m["MRED"], 1e-18)
        ok = dn < 1e-9 and dm < 1e-9
        rows.append(dict(name=name, cells=t.n_cells(),
                         py_NMED=m["NMED"], vl_NMED=r["NMED"],
                         py_MRED=m["MRED"], vl_MRED=r["MRED"],
                         rel_dNMED=dn, rel_dMRED=dm, match=bool(ok)))
        print(f"  {name:22s} cells={t.n_cells():3d} "
              f"NMED py={m['NMED']:.6e} vl={r['NMED']:.6e}  "
              f"MRED py={m['MRED']:.6e} vl={r['MRED']:.6e}  "
              f"{'MATCH' if ok else 'MISMATCH'}")
    with open(os.path.join(OUT, "validation.json"), "w") as f:
        json.dump(rows, f, indent=1)
    nm = sum(1 for r in rows if r["match"])
    print(f"\n{nm}/{len(rows)} designs match to <1e-9 relative")
    return 0 if nm == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
