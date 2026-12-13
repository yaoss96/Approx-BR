"""The designs of Table V (tab:budget, area--delay block) for the FPGA study.

For every family column of the table and every budget row, the design whose
ADP is the table entry: the cheapest design of the family that meets the
budget on all operand pairs, and for the families with three seeds (NSGA-II,
seeded NSGA-II, the policy) that of the seed whose value is the median.  Each
distinct netlist is written once to results/tcad/fpga/v/<id>.v (top module
`mult`, ports A, B, P), and the selection to results/tcad/fpga/designs.json.

    python fpga/select_designs.py
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
sys.path.insert(0, SRC)

import tcad_data as TD  # noqa: E402

# keep the source of every design (tcad_data hashes it but does not store it)
_annotate = TD.annotate


def _keep_src(d, src, operand_bits=None):
    d = _annotate(d, src, operand_bits)
    d["src"] = src
    return d


TD.annotate = _keep_src

import gen_tcad as G  # noqa: E402
import tcad_metrics as TM  # noqa: E402

OUT = os.path.join(SRC, "results", "tcad", "fpga")
VIVADO = """(* use_dsp = "no" *)
module mult(A, B, P);
  input [15:0] A;
  input [15:0] B;
  output [31:0] P;
  assign P = A * B;
endmodule
"""


def library_incdirs():
    """(name, lib) -> include directories of a library design."""
    import baselines as B
    return {(d["name"], d["lib"]): sorted({os.path.dirname(s)
                                           for s in d["srcs"]})
            for d in B.all_designs()}


def pick(designs, eps, key):
    """The design behind TM.best(designs, eps, ADP)."""
    ok = [d for d in designs if d[key] <= eps and np.isfinite(TM.ADP(d))]
    return min(ok, key=TM.ADP) if ok else None


def keep(ids, src):
    """Write a netlist once; return its hash (ids: hash -> design id)."""
    h = hashlib.sha1(src.encode()).hexdigest()
    if h not in ids:
        ids[h] = f"d{len(ids):02d}"
        with open(os.path.join(OUT, "v", ids[h] + ".v"), "w",
                  encoding="utf-8") as fh:
            fh.write(src)
    return h


def main():
    D = G.load_all()
    fam, key = G.families(D, "P1")
    inc = library_incdirs()
    os.makedirs(os.path.join(OUT, "v"), exist_ok=True)
    ids, rows = {}, []
    for e in G.REPS:
        i = int(np.argmin(np.abs(np.log(G.GRID) - np.log(e))))
        eps = float(G.GRID[i])
        for col, name in G.BUDGET_COLS:
            ks = [k for k in fam if k == col or k.startswith(col + "-")]
            best = {k: pick(fam[k], eps, key) for k in ks}
            vals = {k: TM.ADP(d) if d else np.inf for k, d in best.items()}
            if not vals:
                continue
            med = float(np.median(list(vals.values())))
            if not np.isfinite(med):
                rows.append(dict(col=col, name=name, eps=eps, id=None))
                continue
            k = next(k for k in sorted(ks) if vals[k] == med)
            d = best[k]
            h = keep(ids, d["src"])
            # OPACT's designs also exist with the final adder of the other
            # families (collect_opact_orig.py); as in the ASIC comparison,
            # both are implemented and the cheaper one counts
            alt = None
            vf = d.get("vfile") or ""
            if col == "opact" and os.path.exists(vf[:-2] + "_add.v"):
                with open(vf[:-2] + "_add.v", encoding="utf-8") as fh:
                    alt = ids[keep(ids, fh.read())]
            rows.append(dict(
                col=col, name=name, eps=eps, id=ids[h], alt=alt, member=k,
                seed=d.get("seed"), key=h, MRED=d[key], adp=TM.ADP(d),
                area=d["area"], delay=d["delay"], e_op=d.get("e_op"),
                design=d.get("name") or os.path.basename(
                    d.get("vfile") or "") or d.get("family"),
                incdirs=inc.get((d.get("name"), d.get("lib")), [])
                if d.get("family") == "library" else []))
    # exact references: the Dadda tree of Table IV and Vivado's own
    # multiplier built from LUTs (the * operator with DSP inference off)
    dadda = D["exact"]["dadda"]
    refs = [dict(name="Exact Dadda tree", id=ids[keep(ids, dadda["src"])],
                 adp=TM.ADP(dadda)),
            dict(name="Exact, Vivado LUT multiplier", id=ids[keep(ids, VIVADO)])]
    with open(os.path.join(OUT, "designs.json"), "w") as fh:
        json.dump(dict(budgets=[float(G.GRID[int(np.argmin(np.abs(
            np.log(G.GRID) - np.log(e))))]) for e in G.REPS], rows=rows,
            refs=refs), fh, indent=1)
    print(f"{len(rows)} table entries, {len(ids)} distinct designs")
    for r in rows:
        if r["id"]:
            print(f"{100 * r['eps']:6.3f}% {r['name']:15s} {r['id']} "
                  f"ADP={r['adp']:7.1f} MRED={100 * r['MRED']:.3f}% "
                  f"{r['design']}")


if __name__ == "__main__":
    main()
