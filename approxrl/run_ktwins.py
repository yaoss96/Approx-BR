"""Uncompensated (K=0) variants of the designs that a search or a policy
returned with a compensation constant.

The environment picks K from {0, -E[e]} to minimize MED after the CPA
wraparound, but the constant adds |K|/AB to the relative error of small
products and can double MRED.  Under an MRED budget the same tree without it
is a design of its own, and every family built in our environment is credited
with it; the floor and the rules generate both variants themselves
(run_p0.py, run_floor_n.py, run_rules.py).

    python run_ktwins.py results/tcad/ktwins.json \\
        ga=results/tcad/ga_s0.json  nsga2:1=results/tcad/nsga2_s1.json \\
        rl-kappa:0=results/tcad/rl_s0_verified.json@runs/tcad/main_s0/designs

Each twin is the source netlist with the constant of the CPA set to zero,
synthesized in the same flow.  Rows have the format of run_eval.py, without
error metrics (run_exhaustive.py supplies them), plus the fields family,
seed and twin_of (the source netlist).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor

import synth

CPA = re.compile(r"(assign P = row0 \+ row1 \+ \d+)'d\d+;")
KEEP = ("pref", "eps", "cells", "hist", "repaired")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("sources", nargs="+",
                    help="family[:seed]=results.json[@netlist_dir]")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    vdir = os.path.splitext(a.out)[0] + "_designs"
    os.makedirs(vdir, exist_ok=True)
    jobs, seen = [], set()
    for spec in a.sources:
        name, _, rest = spec.partition("=")
        fam, _, seed = name.partition(":")
        path, _, ddir = rest.partition("@")
        ddir = ddir or os.path.splitext(path)[0] + "_designs"
        with open(path) as f:
            data = json.load(f)
        rows = data["rows"] if isinstance(data, dict) else data
        for r in rows:
            if not r.get("netlist") or not r.get("K"):
                continue
            with open(os.path.join(ddir, r["netlist"])) as f:
                twin, n = CPA.subn(r"\1'd0;", f.read())
            assert n == 1, r["netlist"]
            if (name, twin) in seen:            # one design, several queries
                continue
            seen.add((name, twin))
            stem = os.path.splitext(os.path.basename(r["netlist"]))[0]
            tag = f"{fam}{seed}_{stem}_K0".replace(":", "_")
            row = {k: r[k] for k in KEEP if k in r}
            row.update(family=fam, seed=int(seed) if seed else None, K=0,
                       twin_of=r["netlist"], netlist=tag + ".v")
            with open(os.path.join(vdir, tag + ".v"), "w") as f:
                f.write(twin)
            jobs.append((tag, twin, row))
    print(f"{len(jobs)} twins to synthesize", flush=True)

    def run(job):
        tag, v, row = job
        real = synth.synth(v, tag=tag)
        row.update(area=real["area"], delay=real["delay"],
                   power=real["p_total"], adp=real["adp"], pdp=real["pdp"])
        print(f"  {tag:44s} ADP={real['adp']:7.1f}", flush=True)
        return row

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as pool:
        rows = list(pool.map(run, jobs))
    with open(a.out, "w") as f:
        json.dump(dict(meta=dict(seconds=time.time() - t0), rows=rows), f,
                  indent=1)
    print(f"{len(rows)} twins in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
