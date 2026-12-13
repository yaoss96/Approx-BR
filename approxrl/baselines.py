"""Registry of published 16-bit approximate multipliers used as baselines.

Designs are taken verbatim from the two public libraries that ship Verilog:

  AM-Lib     (released with Wu et al., ACM TODAES 2024 survey)
  MulApprox  (Leon et al.)

Every design is measured with the same Verilator harness on the same input-pair
file and synthesised with the same Yosys+OpenROAD script, so the comparison is
apples-to-apples.  Designs whose measured MRED exceeds MRED_SANITY are dropped
automatically -- that is the signature of a signed-arithmetic core being fed
unsigned operands, not of a bad design.
"""

from __future__ import annotations

import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AMLIB = os.path.join(ROOT, "AM-Lib-main", "AM-Lib-main")
MULAPX = os.path.join(ROOT, "MulApprox-main", "MulApprox-main", "verilog")

MRED_SANITY = 0.5


_KW = (r"input\b", r"output\b", r"inout\b", r"wire\b", r"reg\b", r"logic\b",
       r"signed\b", r"parameter\b", r"localparam\b", r"assign\b", r"genvar\b",
       r"integer\b", r"always\b", r"module\b", r"endmodule\b", r"generate\b")


def _strip(txt):
    txt = re.sub(r"//.*", "", txt)
    return re.sub(r"/\*.*?\*/", "", txt, flags=re.S)


def _decls(txt, module):
    """Yield (dir, msb, lsb, [names]) for every port declaration of `module`,
    whether declared ANSI-style in the header or in the body."""
    m = re.search(r"\bmodule\s+" + re.escape(module) + r"\b(.*?)\bendmodule\b",
                  txt, re.S)
    if not m:
        return []
    body = m.group(1)
    # header (up to the first ';') plus any body declarations
    out = []
    for d in re.finditer(
            r"\b(input|output)\b\s*(?:wire|reg|logic)?\s*(?:signed\s*)?"
            r"(?:\[\s*([^\]:]+?)\s*:\s*([^\]]+?)\s*\])?\s*"
            r"((?!" + "|".join(_KW) + r")[A-Za-z_]\w*"
            r"(?:\s*,\s*(?!" + "|".join(_KW) + r")[A-Za-z_]\w*)*)", body):
        names = [x.strip() for x in d.group(4).split(",")]
        if names:
            out.append((d.group(1), d.group(2), d.group(3), names))
    return out


_KEYWORDS = {"input", "output", "inout", "wire", "reg", "logic", "signed",
             "parameter", "localparam", "assign", "genvar", "integer",
             "always", "module", "endmodule", "generate"}


def _evalw(expr, params):
    if expr is None:
        return 0
    e = expr.strip()
    for k, v in (params or {}).items():
        e = re.sub(r"\b" + re.escape(k) + r"\b", str(v), e)
    e = re.sub(r"\bn\b", "16", e)
    try:
        return int(eval(e, {"__builtins__": {}}, {}))
    except Exception:
        return None


def _ports(path, module, params=None):
    """Return (in0, in1, out) for a 16x16 -> 32 unsigned integer multiplier,
    or None if the module does not have that shape."""
    with open(path, encoding="utf-8", errors="replace") as f:
        txt = _strip(f.read())
    ins, outs = [], []
    for kind, msb, lsb, names in _decls(txt, module):
        w = None
        if msb is not None:
            hi, lo = _evalw(msb, params), _evalw(lsb, params)
            if hi is not None and lo is not None:
                w = hi - lo + 1
        else:
            w = 1
        for nm in names:
            (ins if kind == "input" else outs).append((nm, w))
    ins16 = [nm for nm, w in ins if w == 16]
    out32 = [nm for nm, w in outs if w == 32]
    if len(ins16) >= 2 and len(out32) >= 1 and len(ins) == len(ins16):
        return ins16[0], ins16[1], out32[0]
    return None


# ---------------------------------------------------------------------------
# AM-Lib: each design directory has a src/ with a `top` module.
# Parameter sweeps give several accuracy points per family.
# ---------------------------------------------------------------------------

AMLIB_SWEEPS = {
    "BAM":      [dict(HOR=0, VER=v) for v in (8, 12, 14, 16, 18, 20)],
    "SSM":      [dict(m=m) for m in (8, 9, 10)],
    "DRUM":     [dict(k=k) for k in (4, 5, 6, 8)],
    # ALM_SOA's M is inert (changing it leaves the netlist identical, and
    # M=13 breaks the design), so it is used at its default only.
    "IALM_SL":  [dict(M1=5, M2=11)],
    "R4ABE1":   [dict(p=p) for p in (8, 12, 15)],
    "R4ABE2":   [dict(p=p) for p in (8, 12, 15)],
}


def amlib_designs():
    out = []
    for d in sorted(glob.glob(os.path.join(AMLIB, "*"))):
        if not os.path.isdir(d):
            continue
        fam = os.path.basename(d)
        srcdirs = ([os.path.join(d, "src")]
                   if os.path.isdir(os.path.join(d, "src"))
                   else sorted(glob.glob(os.path.join(d, "*", "src")))
                   or sorted(glob.glob(os.path.join(d, "*"))))
        for sd in srcdirs:
            top_v = os.path.join(sd, "top.v")
            if not os.path.exists(top_v):
                continue
            srcs = sorted(glob.glob(os.path.join(sd, "*.v")))
            p = _ports(top_v, "top")
            if not p:
                continue
            sub = os.path.basename(os.path.dirname(sd))
            label = fam if sub in (fam, "") else f"{fam}/{sub}"
            for params in AMLIB_SWEEPS.get(fam, [None]):
                nm = label
                if params:
                    nm += "(" + ",".join(f"{k}={v}" for k, v in params.items()) + ")"
                out.append(dict(name=nm, lib="AM-Lib", srcs=srcs, top="top",
                                ports=p, params=params))
    return out


# ---------------------------------------------------------------------------
# MulApprox: one module per file; helper modules live in the same directory.
# ---------------------------------------------------------------------------

MULAPX_SKIP = re.compile(r"_s$")          # signed variants


def mulapx_designs():
    out = []
    for sub in ("Logaritmic", "Non-logarithmic", "Hybrid"):
        d = os.path.join(MULAPX, sub)
        if not os.path.isdir(d):
            continue
        files = sorted(glob.glob(os.path.join(d, "*.v")))
        for f in files:
            mod = os.path.splitext(os.path.basename(f))[0]
            with open(f, encoding="utf-8", errors="replace") as fh:
                if not re.search(r"\bmodule\s+" + re.escape(mod) + r"\b", fh.read()):
                    continue
            if MULAPX_SKIP.search(mod):
                continue
            p = _ports(f, mod)
            if not p:
                continue
            # each MulApprox file is self-contained: it redefines its own
            # FA / Barrel / LOD helpers, so the files must NOT be compiled
            # together (the duplicate definitions bind to the wrong module and
            # elaboration fails or, worse, silently picks another design's
            # helper).
            out.append(dict(name=mod, lib="MulApprox", srcs=[f], top=mod,
                            ports=p, params=None))
    r4 = os.path.join(MULAPX, "rad4_16bit.v")
    if os.path.exists(r4):
        p = _ports(r4, "rad4_16bit")
        if p:
            out.append(dict(name="rad4_16bit", lib="MulApprox", srcs=[r4],
                            top="rad4_16bit", ports=p, params=None))
    return out


def all_designs():
    return amlib_designs() + mulapx_designs()


if __name__ == "__main__":
    ds = all_designs()
    print(f"{len(ds)} baseline design points")
    for d in ds:
        print(f"  {d['lib']:10s} {d['name']:24s} top={d['top']:14s} "
              f"ports={d['ports']} nsrc={len(d['srcs'])}")
