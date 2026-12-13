"""Verilator-based functional evaluation.

Used for two purposes:
  1. measuring NMED/MRED of the published baseline multipliers, and
  2. cross-validating the fast Python simulator against the Verilog that is
     actually handed to synthesis.

Every design sees the identical input-pair file, so the metrics are directly
comparable.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile

import numpy as np

WORK = os.environ.get("APRL_WORK", "/opt/aprl/work")
CACHE = os.environ.get("APRL_CACHE", "/opt/aprl/cache")
PAIRS = os.environ.get("APRL_PAIRS", "/opt/aprl/pairs.bin")
os.makedirs(WORK, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)

HARNESS = r"""
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include "V{top}.h"

int main(int argc, char** argv) {{
  const char* path = argv[1];
  FILE* f = fopen(path, "rb");
  if (!f) {{ fprintf(stderr, "no pairs file\n"); return 2; }}
  fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
  long N = sz / 8;
  uint32_t* buf = (uint32_t*)malloc(sz);
  if (fread(buf, 1, sz, f) != (size_t)sz) {{ return 2; }}
  fclose(f);

  V{top}* dut = new V{top};
  long double sum_abs = 0.0L, sum_rel = 0.0L;
  long long nerr = 0, nrel = 0; unsigned long long maxabs = 0;
  long double sum_signed = 0.0L;
  for (long i = 0; i < N; i++) {{
    uint32_t a = buf[2*i], b = buf[2*i+1];
    dut->{pa} = a; dut->{pb} = b;
    dut->eval();
    uint64_t p = (uint64_t)dut->{pr};
    uint64_t ex = (uint64_t)a * (uint64_t)b;
    int64_t d = (int64_t)p - (int64_t)ex;
    uint64_t ad = d < 0 ? -d : d;
    sum_abs += (long double)ad;
    sum_signed += (long double)d;
    /* relative error is undefined when the exact product is zero; the
       standard convention in this literature is to exclude those pairs */
    if (ex != 0) {{ sum_rel += (long double)ad / (long double)ex; nrel++; }}
    if (d) nerr++;
    if (ad > maxabs) maxabs = ad;
  }}
  delete dut;
  long double denom = (long double)((1ULL<<{n})-1) * (long double)((1ULL<<{n})-1);
  printf("{{\"N\": %ld, \"MED\": %.10Lg, \"NMED\": %.10Lg, \"MRED\": %.10Lg, "
         "\"ER\": %.10Lg, \"max_abs_err\": %llu, \"bias\": %.10Lg, "
         "\"n_rel\": %lld}}\n",
         N, sum_abs/N, sum_abs/N/denom, sum_rel/(nrel?nrel:1),
         (long double)nerr/N, (unsigned long long)maxabs, sum_signed/N/denom,
         nrel);
  return 0;
}}
"""


_WNO = ("-Wno-WIDTH -Wno-UNOPTFLAT -Wno-CASEINCOMPLETE -Wno-IMPLICIT "
        "-Wno-SELRANGE -Wno-LATCH -Wno-UNSIGNED -Wno-CMPCONST "
        "-Wno-MULTIDRIVEN -Wno-BLKANDNBLK -Wno-PINMISSING "
        "-Wno-DECLFILENAME -Wno-UNUSED -Wno-SYNCASYNCNET -Wno-WIDTHTRUNC "
        "-Wno-WIDTHEXPAND -Wno-VARHIDDEN -Wno-GENUNNAMED -Wno-ASCRANGE")


TABLE_HARNESS = r"""
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include "V{top}.h"
int main(int argc, char** argv) {{
  const int M = {m};
  const int SH = {shift};
  uint64_t* t = (uint64_t*)malloc((size_t)M*M*sizeof(uint64_t));
  V{top}* dut = new V{top};
  for (int a = 0; a < M; a++) for (int b = 0; b < M; b++) {{
    dut->{pa} = ((uint32_t)a) << SH; dut->{pb} = ((uint32_t)b) << SH;
    dut->eval();
    t[(size_t)a*M + b] = ((uint64_t)dut->{pr}) >> (2*SH);
  }}
  FILE* f = fopen(argv[1], "wb");
  fwrite(t, sizeof(uint64_t), (size_t)M*M, f);
  fclose(f);
  return 0;
}}
"""


def product_table(sources, top, n=16, pa="a", pb="b", pr="result",
                  params=None, bits=8, use_cache=True, shift=8):
    """Exact 2**bits x 2**bits table of the design's products, by simulating
    every operand pair.  Lets the application study run the identical kernel
    code on baselines and on our own designs."""
    key_src = []
    for s in sources:
        with open(s, "rb") as f:
            key_src.append(hashlib.sha1(f.read()).hexdigest())
    key = hashlib.sha1(("|".join(sorted(key_src))
                        + f"{top}{params}{n}{bits}{shift}|tab2").encode()).hexdigest()
    cp = os.path.join(CACHE, "tab_" + key + ".npy")
    if use_cache and os.path.exists(cp):
        return np.load(cp)
    d = tempfile.mkdtemp(prefix="vtab_", dir=WORK)
    try:
        wf = os.path.join(d, "aprl_top.v")
        with open(wf, "w") as f:
            f.write(wrapper(top, (pa, pb, pr), params, n))
        main = os.path.join(d, "main.cpp")
        with open(main, "w") as f:
            f.write(TABLE_HARNESS.format(top="aprl_top", pa="A", pb="B",
                                         pr="P", m=1 << bits, shift=shift))
        srcs = " ".join(f'"{s}"' for s in list(sources) + [wf])
        incs = " ".join(f'-I"{p}"' for p in
                        sorted({os.path.dirname(s) for s in sources}))
        cmd = (f'verilator --cc --exe --build -O3 -CFLAGS "-O2" '
               f'--top-module aprl_top --Mdir {d}/obj -o sim -Wno-fatal '
               f'{_WNO} {incs} {srcs} "{main}"')
        p = subprocess.run(cmd, shell=True, cwd=d, capture_output=True,
                           text=True, timeout=1200)
        exe = os.path.join(d, "obj", "sim")
        if not os.path.exists(exe):
            raise RuntimeError(f"verilator build failed\n{p.stderr[-2000:]}")
        out = os.path.join(d, "tab.bin")
        subprocess.run([exe, out], check=True, timeout=1800)
        t = np.fromfile(out, dtype=np.uint64).astype(np.int64)
        t = t.reshape(1 << bits, 1 << bits)
        np.save(cp, t)
        return t
    finally:
        shutil.rmtree(d, ignore_errors=True)


APPLY_HARNESS = r"""
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include "V{top}.h"
int main(int argc, char** argv) {{
  FILE* f = fopen(argv[1], "rb");
  fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
  long N = sz / 8;
  uint32_t* b = (uint32_t*)malloc(sz);
  if (fread(b, 1, sz, f) != (size_t)sz) return 2;
  fclose(f);
  V{top}* d = new V{top};
  uint32_t* o = (uint32_t*)malloc((size_t)N * 4);
  for (long i = 0; i < N; i++) {{
    d->{pa} = b[2*i]; d->{pb} = b[2*i+1]; d->eval();
    o[i] = (uint32_t)d->{pr};
  }}
  FILE* g = fopen(argv[2], "wb");
  fwrite(o, 4, (size_t)N, g);
  fclose(g);
  return 0;
}}
"""


_APPLY_CACHE = {}


def build_apply(sources, top, n=16, pa="a", pb="b", pr="result", params=None):
    """Build (once) a Verilator executable that maps operand pairs to products.

    The application kernels call this dozens of times per design; rebuilding
    each time costs more than the simulation itself.
    """
    key = (tuple(sources), top, n, pa, pb, pr, str(params))
    if key in _APPLY_CACHE:
        return _APPLY_CACHE[key]
    d = tempfile.mkdtemp(prefix="vapp_", dir=WORK)
    wf = os.path.join(d, "aprl_top.v")
    with open(wf, "w") as f:
        f.write(wrapper(top, (pa, pb, pr), params, n))
    main = os.path.join(d, "main.cpp")
    with open(main, "w") as f:
        f.write(APPLY_HARNESS.format(top="aprl_top", pa="A", pb="B", pr="P"))
    srcs = " ".join(f'"{s}"' for s in list(sources) + [wf])
    incs = " ".join(f'-I"{p}"' for p in
                    sorted({os.path.dirname(s) for s in sources}))
    cmd = (f'verilator --cc --exe --build -O3 -CFLAGS "-O2" '
           f'--top-module aprl_top --Mdir {d}/obj -o sim -Wno-fatal '
           f'{_WNO} {incs} {srcs} "{main}"')
    p = subprocess.run(cmd, shell=True, cwd=d, capture_output=True,
                       text=True, timeout=1200)
    exe = os.path.join(d, "obj", "sim")
    if not os.path.exists(exe):
        shutil.rmtree(d, ignore_errors=True)
        raise RuntimeError(f"verilator build failed\n{p.stderr[-1500:]}")
    _APPLY_CACHE[key] = (d, exe)
    return _APPLY_CACHE[key]


def products(sources, top, A, B, n=16, pa="a", pb="b", pr="result",
             params=None):
    """Approximate products of arbitrary operand pairs, via Verilator."""
    d, exe = build_apply(sources, top, n, pa, pb, pr, params)
    pf = os.path.join(d, "p.bin")
    arr = np.empty(2 * len(A), dtype=np.uint32)
    arr[0::2] = A
    arr[1::2] = B
    arr.tofile(pf)
    out = os.path.join(d, "o.bin")
    subprocess.run([exe, pf, out], check=True, timeout=3600)
    return np.fromfile(out, dtype=np.uint32).astype(np.int64)


def _products_uncached(sources, top, A, B, n=16, pa="a", pb="b", pr="result",
                       params=None):
    d = tempfile.mkdtemp(prefix="vapp_", dir=WORK)
    try:
        wf = os.path.join(d, "aprl_top.v")
        with open(wf, "w") as f:
            f.write(wrapper(top, (pa, pb, pr), params, n))
        main = os.path.join(d, "main.cpp")
        with open(main, "w") as f:
            f.write(APPLY_HARNESS.format(top="aprl_top", pa="A", pb="B", pr="P"))
        srcs = " ".join(f'"{s}"' for s in list(sources) + [wf])
        incs = " ".join(f'-I"{p}"' for p in
                        sorted({os.path.dirname(s) for s in sources}))
        cmd = (f'verilator --cc --exe --build -O3 -CFLAGS "-O2" '
               f'--top-module aprl_top --Mdir {d}/obj -o sim -Wno-fatal '
               f'{_WNO} {incs} {srcs} "{main}"')
        p = subprocess.run(cmd, shell=True, cwd=d, capture_output=True,
                           text=True, timeout=1200)
        if not os.path.exists(f"{d}/obj/sim"):
            raise RuntimeError(f"verilator build failed\n{p.stderr[-1500:]}")
        pf = os.path.join(d, "p.bin")
        arr = np.empty(2 * len(A), dtype=np.uint32)
        arr[0::2] = A
        arr[1::2] = B
        arr.tofile(pf)
        out = os.path.join(d, "o.bin")
        subprocess.run([f"{d}/obj/sim", pf, out], check=True, timeout=3600)
        return np.fromfile(out, dtype=np.uint32).astype(np.int64)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def write_pairs(A, B, path=PAIRS):
    arr = np.empty(2 * len(A), dtype=np.uint32)
    arr[0::2] = A
    arr[1::2] = B
    arr.tofile(path)
    return path


def wrapper(top, ports, params=None, n=16, name="aprl_top"):
    """A fixed-interface wrapper around any baseline.

    Parameters are overridden by explicit instantiation rather than Verilator's
    -pvalue, which silently does nothing for some of these designs.  Synthesis
    uses the same wrapper, so functional and PPA results describe exactly the
    same circuit.
    """
    i0, i1, o = ports
    pm = ""
    if params:
        pm = "#(" + ", ".join(f".{k}({v})" for k, v in params.items()) + ") "
    return (f"module {name}(A, B, P);\n"
            f"  input [{n-1}:0] A; input [{n-1}:0] B; output [{2*n-1}:0] P;\n"
            f"  {top} {pm}u0(.{i0}(A), .{i1}(B), .{o}(P));\n"
            f"endmodule\n")


def evaluate(sources, top, n=16, pa="a", pb="b", pr="result",
             params=None, pairs=PAIRS, extra_flags="", use_cache=True,
             wrap=True):
    """Verilate `sources` and measure error metrics over the pair file."""
    key_src = []
    for s in sources:
        with open(s, "rb") as f:
            key_src.append(hashlib.sha1(f.read()).hexdigest())
    key = hashlib.sha1(("|".join(sorted(key_src)) + f"{top}{params}{n}{wrap}"
                        + os.path.basename(pairs)
                        + str(os.path.getsize(pairs)) + "|v2").encode()).hexdigest()
    cp = os.path.join(CACHE, "vsim_" + key + ".json")
    if use_cache and os.path.exists(cp):
        with open(cp) as f:
            return json.load(f)

    d = tempfile.mkdtemp(prefix="vsim_", dir=WORK)
    try:
        vtop, vpa, vpb, vpr = top, pa, pb, pr
        extra_src = []
        if wrap:
            vtop, vpa, vpb, vpr = "aprl_top", "A", "B", "P"
            wf = os.path.join(d, "aprl_top.v")
            with open(wf, "w") as f:
                f.write(wrapper(top, (pa, pb, pr), params, n))
            extra_src.append(wf)
        main = os.path.join(d, "main.cpp")
        with open(main, "w") as f:
            f.write(HARNESS.format(top=vtop, pa=vpa, pb=vpb, pr=vpr, n=n))
        pflag = ""
        srcs = " ".join(f'"{s}"' for s in list(sources) + extra_src)
        incs = " ".join(f'-I"{p}"' for p in
                        sorted({os.path.dirname(s) for s in sources}))
        # style warnings are silenced individually; genuine elaboration errors
        # must stay fatal, otherwise Verilator emits a stub that silently
        # produces garbage (this is how a whole design family can look like it
        # has 100% error).
        wno = _WNO
        cmd = (f'verilator --cc --exe --build -O3 -CFLAGS "-O2" '
               f'--top-module {vtop} --Mdir {d}/obj -o sim '
               f'-Wno-fatal {wno} {incs} {extra_flags} {pflag} {srcs} "{main}"')
        p = subprocess.run(cmd, shell=True, cwd=d, capture_output=True,
                           text=True, timeout=1200)
        exe = os.path.join(d, "obj", "sim")
        err = "\n".join(l for l in (p.stderr + p.stdout).splitlines()
                        if "%Error" in l)
        if err:
            raise RuntimeError("verilator elaboration error\n" + err[:2000])
        if not os.path.exists(exe):
            raise RuntimeError(f"verilator build failed\n{p.stderr[-3000:]}")
        r = subprocess.run([exe, pairs], capture_output=True, text=True,
                           timeout=3600)
        if r.returncode != 0:
            raise RuntimeError(f"sim failed\n{r.stderr[-2000:]}")
        res = json.loads(r.stdout.strip().splitlines()[-1])
        with open(cp, "w") as f:
            json.dump(res, f)
        return res
    finally:
        shutil.rmtree(d, ignore_errors=True)
