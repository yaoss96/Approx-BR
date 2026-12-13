"""Simulation-based power (glpower.py) for every reported design.

    python run_glpower.py rows results/tcad/rl_s0.json@runs/tcad/main_s0/designs
    python run_glpower.py floor | library | exact

Results are cached by the hash of the netlist in
results/tcad/glpower_cache.json; each entry holds the vectorless, zero-delay
and delay-annotated power reports (W).  Library designs are simulated on the
operands of their protocol: 16-bit for the unsigned ones, non-negative 15-bit
for the signed ones (P2).
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import glpower

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "tcad")
CACHE = os.path.join(OUT, "glpower_cache.json")


def _load():
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            return json.load(f)
    return {}


def _save(c):
    from run_exhaustive import merge_json
    merge_json(CACHE, c, _load)


NVEC = 1000      # random operand pairs per simulation (2 us at 2 ns)


def measure(src, cache, incdirs=(), operand_bits=None):
    key = hashlib.sha1((src + f"|{operand_bits}|{NVEC}").encode()).hexdigest()
    if key not in cache:
        cache[key] = glpower.gate_level_power(src, nvec=NVEC, incdirs=incdirs,
                                              operand_bits=operand_bits)
        _save(cache)
    return cache[key]


def main():
    mode = sys.argv[1]
    cache = _load()
    out = {}
    t0 = time.time()
    from cells import library_verilog
    if mode == "rows":
        for arg in sys.argv[2:]:
            path, _, ddir = arg.partition("@")
            if not ddir:
                ddir = os.path.splitext(path)[0] + "_designs"
            with open(path) as f:
                data = json.load(f)
            rows = data["rows"] if isinstance(data, dict) else data
            for r in rows:
                vfile = os.path.join(ddir, r.get("netlist") or "-")
                if not os.path.exists(vfile):
                    continue
                with open(vfile) as f:
                    src = f.read()
                out[f"{path}|{r['pref']}|{r['eps']:.6e}"] = measure(src, cache)
        name = "glp_rows"
    elif mode == "floor":
        import exact_trees as et
        with open(os.path.join(HERE, "results", "p0_trunc.json")) as f:
            for r in json.load(f):
                t = et.build(r["kind"], 16, trunc=r["trunc"])
                src = library_verilog() + "\n" + t.verilog(K=r["K"])
                out[f"{r['kind']}|{r['trunc']}"] = measure(src, cache)
        name = "glp_floor"
    elif mode == "exact":
        import exact_trees as et
        from ppa import characterize, delay_table
        from tree import build_uniform, emit_verilog
        delays = delay_table(characterize())
        for nm in ("EX4:2", "EX3:2"):
            t = build_uniform(16, nm, delays)
            out[f"greedy {nm}"] = measure(
                library_verilog() + "\n" + emit_verilog(t, K=0), cache)
        for kind in ("dadda", "wallace"):
            out[kind] = measure(library_verilog() + "\n" +
                                et.build(kind, 16).verilog(K=0), cache)
        name = "glp_exact"
    elif mode == "library":
        import baselines as B
        import run_baselines as RB
        with open(os.path.join(HERE, "results", "baselines.json")) as f:
            info = {r["name"] + "|" + r["lib"]: r for r in json.load(f)}
        for d in B.all_designs():
            key = d["name"] + "|" + d["lib"]
            r = info.get(key, {})
            if not (r.get("ok") or r.get("ok15")):
                continue
            src = "\n".join(open(s, encoding="utf-8", errors="replace").read()
                            for s in d["srcs"]) + "\n" + RB.wrap(d)
            incd = sorted({os.path.dirname(s) for s in d["srcs"]})
            try:
                out[key] = measure(src, cache, incd,
                                   operand_bits=None if r.get("ok") else 15)
            except Exception as e:                     # pragma: no cover
                out[key] = dict(error=str(e)[:300])
        name = "glp_library"
    else:
        raise SystemExit(__doc__)
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(out)} designs in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
