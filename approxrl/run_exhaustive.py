"""Exhaustive error metrics (all operand pairs) for every reported design.

    python run_exhaustive.py rows results/tcad/rl_s0.json [more.json ...]
    python run_exhaustive.py floor
    python run_exhaustive.py library

Sampled MRED is dominated by a handful of small products when a design adds a
compensation constant, so feasibility and every comparison use these numbers.
P1 enumerates all 2**32 pairs of 16-bit operands, P2 all 2**30 pairs of
non-negative 15-bit operands.  Every design goes through the same path:
Verilog, Yosys and-inverter graph, bit-sliced evaluation (on the GPU when
available, else with the C program of exhaustive.py).  Results are cached by
the hash of the netlist in results/tcad/exhaustive_cache.json.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import exhaustive

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results", "tcad")
CACHE = os.path.join(OUT, "exhaustive_cache.json")


def _load_cache():
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            return json.load(f)
    return {}


def merge_json(path, c, load):
    """Merge dict c into the JSON file at path under a lock file, so that
    concurrent runs do not drop each other's entries."""
    lock = path + ".lock"
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            break
        except FileExistsError:
            if time.time() - t0 > 120:          # stale lock of a killed run
                try:
                    os.remove(lock)
                except OSError:
                    pass
                t0 = time.time()
            time.sleep(0.2)
    try:
        for attempt in range(20):
            try:
                c.update({k: v for k, v in load().items() if k not in c})
                tmp = f"{path}.{os.getpid()}.tmp"
                with open(tmp, "w") as f:
                    json.dump(c, f)
                os.replace(tmp, path)
                return
            except (PermissionError, json.JSONDecodeError):
                # Windows refuses to replace a file another process is reading
                time.sleep(0.5 * (attempt + 1))
        raise RuntimeError("could not update " + path)
    finally:
        os.remove(lock)


def _save_cache(c):
    merge_json(CACHE, c, _load_cache)


def evaluate(src, cache, incdirs=(), n=16):
    key = hashlib.sha1(src.encode()).hexdigest()
    if key in cache:
        return cache[key]
    aag, amap = exhaustive.aig_from_verilog(src, "mult", incdirs)
    res = {}
    for tag, nb in (("P1", n), ("P2", n - 1)):
        try:
            import torch
            if not torch.cuda.is_available():
                raise RuntimeError
            import exhaustive_gpu
            m = exhaustive_gpu.aig_error_jit(aag, amap, n=n, nb=nb)
        except Exception:
            m = exhaustive._run(exhaustive.emit_c_aig(aag, amap, n, nb),
                                None, None)
            m.pop("hist", None)
        res[tag] = m
    cache[key] = res
    return res


def main():
    n = 16
    if "--n" in sys.argv:                       # operand width of the designs
        i = sys.argv.index("--n")
        n = int(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    mode = sys.argv[1]
    cache = _load_cache()
    out = {}
    t0 = time.time()
    if mode == "rows":
        # arguments: results.json[@netlist_dir]; the default netlist directory
        # is <results stem>_designs next to the file (run_search.py's layout)
        for arg in sys.argv[2:]:
            path, _, ddir = arg.partition("@")
            if not ddir:
                ddir = os.path.splitext(path)[0] + "_designs"
            with open(path) as f:
                data = json.load(f)
            rows = data["rows"] if isinstance(data, dict) else data
            for r in rows:
                if not r.get("netlist"):
                    continue
                vfile = os.path.join(ddir, r["netlist"])
                if not os.path.exists(vfile):
                    print("  missing", vfile)
                    continue
                with open(vfile) as f:
                    src = f.read()
                out[f"{path}|{r['pref']}|{r['eps']:.6e}"] = evaluate(src, cache,
                                                                     n=n)
                _save_cache(cache)
        name = "exh_rows"
    elif mode == "floor":
        import exact_trees as et
        from cells import library_verilog
        with open(os.path.join(HERE, "results", "p0_trunc.json")) as f:
            floor = json.load(f)
        for r in floor:
            t = et.build(r["kind"], 16, trunc=r["trunc"])
            src = library_verilog() + "\n" + t.verilog(K=r["K"])
            out[f"{r['kind']}|{r['trunc']}"] = evaluate(src, cache)
            _save_cache(cache)
        name = "exh_floor"
    elif mode == "library":
        import baselines as B
        import run_baselines as RB
        for d in B.all_designs():
            src = "\n".join(open(s, encoding="utf-8", errors="replace").read()
                            for s in d["srcs"]) + "\n" + RB.wrap(d)
            incd = sorted({os.path.dirname(s) for s in d["srcs"]})
            try:
                out[d["name"] + "|" + d["lib"]] = evaluate(src, cache, incd)
            except Exception as e:                     # pragma: no cover
                out[d["name"] + "|" + d["lib"]] = dict(error=str(e)[:300])
            _save_cache(cache)
        name = "exh_library"
    else:
        raise SystemExit(__doc__)
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{len(out)} designs in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
