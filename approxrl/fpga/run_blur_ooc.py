"""Utilization and maximum frequency of the blur application of every design
(blur_engine.v: line buffer, 25 multipliers, adder tree, normalization) on the
ZCU104's XCZU7EV (-2), out of context.

The engines are implemented in batches of about eight, one batch at a time,
each engine on a clock of its own constrained at the Fmax of its multiplier
alone (ooc.json).  Fmax = 1 / (T - min(WNS, WPWS)): the frequency the routed
engine reaches at that constraint, at most that of the global clock buffer.
Results: results/tcad/fpga/blur_ooc.json.

    python fpga/run_blur_ooc.py <work dir (ASCII)> <threads> <batch> [<batch>...]
    python fpga/run_blur_ooc.py merge
    python fpga/run_blur_ooc.py slices <work dir>
(batches 0..NB-1, balanced by estimated LUTs; each batch is written to
blur_ooc_b<batch>.json and skipped when that file exists; merge joins them;
slices adds the slices of each engine, counted on the routed batches.
The board designs, build_sys.py --blur, take the engines of two batches.)
"""

from __future__ import annotations

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rtl  # noqa: E402
import run_ooc as R  # noqa: E402

NB = 8
OUT = os.path.join(rtl.RES, "blur_ooc.json")


def engines():
    """The designs of the table (OPACT: the adder chosen there, cheaper in
    LUTs times period) and the two exact references, with their multipliers'
    out-of-context results."""
    sel, _ = rtl.designs()
    with open(os.path.join(rtl.RES, "ooc.json")) as fh:
        O = json.load(fh)["designs"]

    def lutns(i):
        return O[i]["luts"] / O[i]["fmax"]
    ids = set()
    for r in sel["rows"]:
        if r["id"]:
            ids.add(min([r["id"]] + ([r["alt"]] if r.get("alt") else []),
                        key=lutns))
    ids |= {r["id"] for r in sel["refs"]}
    return sorted(ids), O


def batches():
    ids, O = engines()
    est = {i: 25 * O[i]["luts"] + 1500 for i in ids}
    B = [[] for _ in range(NB)]
    for i in sorted(ids, key=lambda i: -est[i]):
        min(B, key=lambda b: sum(est[j] for j in b)).append(i)
    return [sorted(b) for b in B], O


def board_batches():
    """The engines of each board design: batches 2k and 2k + 1."""
    B, _ = batches()
    return [sorted(B[k] + B[k + 1]) for k in range(0, NB, 2)]


def pulse_width(path):
    """clock -> (WNS, WPWS) from the intra-clock table of a timing summary."""
    out, on = {}, False
    for ln in open(path):
        if ln.startswith("| Intra Clock Table"):
            on = True
        elif ln.startswith("| Inter Clock Table"):
            break
        elif on:
            f = ln.split()
            if len(f) >= 13 and f[0].startswith("clk_"):
                try:
                    out[f[0][4:]] = (float(f[1]), float(f[9]))
                except ValueError:
                    pass
    return out


def run_batch(root, threads, b, ids, O):
    work = os.path.join(root, f"batch{b}")
    os.makedirs(work, exist_ok=True)
    for s in ("ooc_synth.tcl", "ooc_impl.tcl"):
        shutil.copy(os.path.join(HERE, s), work)
    t1 = {i: round(max(1e3 / O[i]["fmax"], R.BUFG_MIN_NS), 3) for i in ids}
    if not os.path.exists(os.path.join(work, "post_synth.dcp")):
        rtl.write_blur_sources(ids, work, "ooc_top")
        with open(os.path.join(work, "synth.xdc"), "w") as fh:
            for i in ids:
                fh.write(f"create_clock -period {t1[i]:.3f} -name clk_{i} "
                         f"[get_ports clk_{i}]\n")
        R.vivado(work, "ooc_synth.tcl", [".", str(threads), R.PART],
                 "synth.log")
    r1 = R.impl(work, threads, "r1", t1, True)
    p1 = pulse_width(os.path.join(work, "timing_r1.rpt"))
    util = R.utilization(os.path.join(work, "util_r1.rpt"))
    res = {}
    for i in ids:
        slack = min(r1[i]["wns"], p1[i][1])
        res[i] = dict(batch=b, T=t1[i], wns=r1[i]["wns"], wpws=p1[i][1],
                      met=slack >= 0,
                      fmax=1e3 / max(t1[i] - slack, R.BUFG_MIN_NS),
                      luts=util[i][0], ffs=util[i][1], brams=util[i][2],
                      dsps=util[i][3], carry8=r1[i]["carry8"])
    return res


def slices(root):
    """Slices of every engine, counted on the routed batches
    (ooc_slices.tcl), into the batch files; then merge."""
    for b in range(NB):
        out = OUT.replace(".json", f"_b{b}.json")
        with open(out) as fh:
            res = json.load(fh)
        if all("slices" in r for r in res.values()):
            continue
        work = os.path.join(root, f"batch{b}")
        shutil.copy(os.path.join(HERE, "ooc_slices.tcl"), work)
        R.vivado(work, "ooc_slices.tcl", ["routed_r1.dcp", "slices_r1.txt"],
                 "slices.log")
        with open(os.path.join(work, "slices_r1.txt")) as fh:
            for ln in fh:
                i, clb, clbl, clbm, sites = ln.split()
                # Vivado's count and the slice sites holding the engine
                assert int(clb) == int(sites), (i, clb, sites)
                res[i].update(slices=int(clb), slicel=int(clbl),
                              slicem=int(clbm))
        assert all("slices" in r for r in res.values()), f"batch {b}"
        with open(out, "w") as fh:
            json.dump(res, fh, indent=1)
        for i, r in sorted(res.items()):
            print(f"batch {b} {i} LUT={r['luts']:6d} slices={r['slices']:5d}",
                  flush=True)
    merge()


def merge():
    """The batch files into blur_ooc.json, once all batches are done."""
    allres = {}
    for b in range(NB):
        with open(OUT.replace(".json", f"_b{b}.json")) as fh:
            allres.update(json.load(fh))
    with open(OUT, "w") as fh:
        json.dump(dict(part=R.PART, tool="Vivado 2024.2",
                       bufg_min_ns=R.BUFG_MIN_NS, designs=allres), fh, indent=1)


def main():
    if sys.argv[1] == "merge":
        return merge()
    if sys.argv[1] == "slices":
        return slices(os.path.abspath(sys.argv[2]))
    root = os.path.abspath(sys.argv[1])
    threads = int(sys.argv[2])
    B, O = batches()
    for b in map(int, sys.argv[3:]):
        out = OUT.replace(".json", f"_b{b}.json")
        if os.path.exists(out):
            continue
        res = run_batch(root, threads, b, B[b], O)
        with open(out, "w") as fh:
            json.dump(res, fh, indent=1)
        for i, r in sorted(res.items()):
            print(f"batch {b} {i} LUT={r['luts']:6d} BRAM={r['brams']} "
                  f"Fmax={r['fmax']:6.1f} MHz met={r['met']}", flush=True)


if __name__ == "__main__":
    main()
