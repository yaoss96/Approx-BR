"""Exhaustive error evaluation of a compressor-tree multiplier in compiled C.

    m = exact_error(tree, K)                 # all 2**(2n) operand pairs
    m = exact_error(tree, K, pairs=(A, B))   # given pairs (cross-check)

The tree is emitted as a bit-sliced C program: 64 operand pairs per machine
word, every cell evaluated from the same truth table that cells.cell_verilog
turns into Verilog (sum in bit 0, carries in thermometer order), and the final
adder computed as (row0 + row1 + K) mod 2**(2n), so the result is that of the
netlist.  With OpenMP, a 16-bit design takes tens of seconds for all 2**32
pairs.  Besides NMED, MRED (AB = 0 excluded), ER, WCE and the mean error, the
program returns a log2 histogram of |error| and the fraction of pairs whose
relative error exceeds 0.1%, 1% and 10%.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile

import numpy as np

CC = os.environ.get("APRL_CC", "gcc")
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("APRL_EXH_BUILD",
                       os.path.join(tempfile.gettempdir(), "aprl_exhaustive"))


def _cell_fn(spec):
    """C function evaluating one cell type on bit-sliced words."""
    k, nc = spec.arity, spec.n_carry
    outs = []                                      # truth table per output
    for b in range(1 + nc):
        col = []
        for v in spec.tt:
            col.append((v & 1) if b == 0 else int((v >> 1) > b - 1))
        outs.append(col)
    args = ", ".join(f"W x{j}" for j in range(k))
    oargs = ", ".join(f"W *o{b}" for b in range(1 + nc))
    L = [f"static inline void cell_{_cname(spec.name)}({args}, {oargs})", "{"]
    for m in range(1 << k):
        lits = [f"x{j}" if (m >> j) & 1 else f"~x{j}" for j in range(k)]
        L.append(f"    W m{m} = {' & '.join(lits)};")
    for b, col in enumerate(outs):
        ones = [m for m in range(1 << k) if col[m]]
        zeros = [m for m in range(1 << k) if not col[m]]
        if not ones:
            expr = "0"
        elif not zeros:
            expr = "~(W)0"
        elif len(ones) <= len(zeros):
            expr = " | ".join(f"m{m}" for m in ones)
        else:
            expr = "~(" + " | ".join(f"m{m}" for m in zeros) + ")"
        L.append(f"    *o{b} = {expr};")
    L.append("}")
    return "\n".join(L)


def _cname(name):
    return name.replace(":", "_").replace("-", "_")


def _header(nb, nin, nden, ncol):
    """nb: operand bits enumerated; nin: operand width of the circuit;
    nden: width that normalizes NMED, (2**nden - 1)**2; ncol: product bits."""
    return ["#include <stdint.h>", "#include <stdio.h>", "#include <stdlib.h>",
            "#include <string.h>", "#include <math.h>", "#include <omp.h>",
            "typedef uint64_t W;",
            f"#define NB {nb}", f"#define NIN {nin}", f"#define NDEN {nden}",
            f"#define NCOL {ncol}"]


# ---------------------------------------------------------------------------
# Any Verilog design, through an and-inverter graph
# ---------------------------------------------------------------------------

AIG_YS = """read_verilog {incs}{src}
hierarchy -check -top {top}
proc; flatten; opt; memory; opt; techmap; opt
setundef -zero
aigmap
opt_clean -purge
write_aiger -ascii -map {mapf} {out}
"""


def aig_from_verilog(src, top="mult", incdirs=()):
    """(aag text, map text) of a design, via the local Yosys.  On machines
    where Yosys runs elsewhere this function is replaced (see the bridge)."""
    import synth
    d = tempfile.mkdtemp(prefix="aprl_aig_")
    with open(os.path.join(d, "d.v"), "w") as f:
        f.write(src)
    incs = "".join(f"-I{q} " for q in incdirs)
    with open(os.path.join(d, "a.ys"), "w") as f:
        f.write(AIG_YS.format(incs=incs, src=os.path.join(d, "d.v"), top=top,
                              mapf=os.path.join(d, "a.map"),
                              out=os.path.join(d, "a.aag")))
    try:
        subprocess.run(f"{synth.YOSYS} -q -s {os.path.join(d, 'a.ys')}",
                       shell=True, check=True, capture_output=True)
        return (open(os.path.join(d, "a.aag")).read(),
                open(os.path.join(d, "a.map")).read())
    except subprocess.CalledProcessError:
        # Yosys' map writer aborts (dict::at) when an output bit is wired
        # straight to an input bit; the symbol table names the same ports
        ys = os.path.join(d, "a.ys")
        with open(ys) as f:
            script = f.read().replace(
                f"-map {os.path.join(d, 'a.map')}", "-symbols")
        with open(ys, "w") as f:
            f.write(script)
        subprocess.run(f"{synth.YOSYS} -q -s {ys}",
                       shell=True, check=True, capture_output=True)
        aag = open(os.path.join(d, "a.aag")).read()
        return aag, symbols_to_map(aag)


def symbols_to_map(aag):
    """The port lines of a `write_aiger -map` file from the symbol table."""
    out = []
    for ln in aag.split("\n"):
        m = re.match(r"([io])(\d+) (\S+?)(?:\[(\d+)\])?$", ln)
        if m:
            kind = "input" if m.group(1) == "i" else "output"
            out.append(f"{kind} {m.group(2)} {m.group(4) or 0} {m.group(3)}")
    return "\n".join(out) + "\n"


def parse_aag(aag, amap, n, pa="A", pb="B", pp="P"):
    """(input var -> (port, bit), AND gates, output literals) of a design."""
    lines = aag.split("\n")
    M, I, Lt, O, An = (int(x) for x in lines[0].split()[1:6])
    assert Lt == 0, "combinational designs only"
    ins = [int(lines[1 + i]) for i in range(I)]
    outs = [int(lines[1 + I + i]) for i in range(O)]
    gates = [tuple(int(x) for x in lines[1 + I + O + i].split())
             for i in range(An)]
    port_in, port_out = {}, {}
    for ln in amap.split("\n"):
        f = ln.split()
        if len(f) == 4 and f[0] == "input":
            port_in[int(f[1])] = (f[3], int(f[2]))
        elif len(f) == 4 and f[0] == "output":
            port_out[int(f[1])] = (f[3], int(f[2]))
    assert len(outs) == 2 * n and all(
        v == (pp, k) for k, v in port_out.items()), "unexpected output order"
    return {ins[k] >> 1: port_in[k] for k in range(I)}, gates, outs


def aig_products(aag, amap, X, Y, n=16, ports=("A", "B", "P")):
    """Products of the design for operand arrays X, Y (numpy, bit-sliced)."""
    pa, pb, pp = ports
    inmap, gates, outs = parse_aag(aag, amap, n, pa, pb, pp)
    X = np.asarray(X, dtype=np.uint64)
    Y = np.asarray(Y, dtype=np.uint64)
    N = len(X)
    pad = (-N) % 64
    if pad:
        X = np.concatenate([X, np.zeros(pad, np.uint64)])
        Y = np.concatenate([Y, np.zeros(pad, np.uint64)])

    def pack(v, bit):
        return np.packbits(((v >> np.uint64(bit)) & np.uint64(1))
                           .astype(np.uint8), bitorder="little").view(np.uint64)

    val = {}
    for var, (port, bit) in inmap.items():
        val[var] = pack(X if port == pa else Y, bit)
    zero = np.zeros(len(X) // 64, dtype=np.uint64)

    def lit(x):
        if x < 2:
            return ~zero if x == 1 else zero
        w = val[x >> 1]
        return ~w if x & 1 else w

    for lhs, r0, r1 in gates:
        val[lhs >> 1] = lit(r0) & lit(r1)
    P = np.zeros(len(X), dtype=np.int64)
    for j, x in enumerate(outs):
        bits = np.unpackbits(lit(x).view(np.uint8), bitorder="little")
        P += bits.astype(np.int64) << j
    return P[:N]


def emit_c_aig(aag, amap, n, nb=None, pa="A", pb="B", pp="P"):
    """Bit-sliced C for an AIGER design with ports pa, pb (n bits) and pp."""
    nb = n if nb is None else nb
    inmap, gates, outs = parse_aag(aag, amap, n, pa, pb, pp)

    def lit(x):
        if x < 2:
            return "~(W)0" if x == 1 else "(W)0"
        return ("~" if x & 1 else "") + f"v{x >> 1}"

    L = _header(nb, n, n, 2 * n)
    L.append("static void eval_block(const W *a, const W *b, W *p)")
    L.append("{")
    for var, (name, bit) in sorted(inmap.items()):
        src = {pa: "a", pb: "b"}[name]
        L.append(f"    W v{var} = {src}[{bit}];")
    for g in gates:
        L.append(f"    W v{g[0] >> 1} = {lit(g[1])} & {lit(g[2])};")
    # Yosys leaves constant outputs out of the map; the outputs are listed in
    # port-bit order, which parse_aag checks against the mapped ones.
    for k, x in enumerate(outs):
        L.append(f"    p[{k}] = {lit(x)};")
    L.append("}")
    L.append(_MAIN)
    return "\n".join(L)


def emit_c(tree, K):
    n, ncol = tree.n, tree.ncol
    specs = {}
    for c in tree.cells:
        specs[c.spec.name] = c.spec
    L = _header(n, n, n, ncol)
    L.append(f"static const uint64_t KCONST = {K & ((1 << ncol) - 1)}ULL;")
    for s in specs.values():
        L.append(_cell_fn(s))
    L.append("static void eval_block(const W *a, const W *b, W *p)")
    L.append("{")
    for s in tree.sigs:
        if s.src[0] == "pp":
            _, i, k = s.src
            L.append(f"    W {s.name} = a[{i}] & b[{k}];")
    for c in tree.cells:
        for o in c.outs:
            L.append(f"    W {o.name};")
        ins = ", ".join(s.name for s in c.ins)
        outs = ", ".join(f"&{o.name}" for o in c.outs)
        L.append(f"    cell_{_cname(c.spec.name)}({ins}, {outs});")
    r0, r1 = [], []
    for j in range(ncol):
        col = sorted(tree.cols[j], key=lambda s: s.at)
        r0.append(col[0].name if len(col) > 0 else "0")
        r1.append(col[1].name if len(col) > 1 else "0")
    L.append(f"    W r0[NCOL] = {{{', '.join(r0)}}};")
    L.append(f"    W r1[NCOL] = {{{', '.join(r1)}}};")
    L.append(_ADDER)
    L.append("}")
    L.append(_MAIN)
    return "\n".join(L)


_ADDER = r"""
    W t[NCOL], c = 0;
    for (int j = 0; j < NCOL; j++) {
        W x = r0[j], y = r1[j];
        t[j] = x ^ y ^ c;
        c = (x & y) | (c & (x ^ y));
    }
    c = 0;
    for (int j = 0; j < NCOL; j++) {
        W kb = ((KCONST >> j) & 1) ? ~(W)0 : 0;
        p[j] = t[j] ^ kb ^ c;
        c = (t[j] & kb) | (c & (t[j] ^ kb));
    }"""

_MAIN = r"""
typedef struct {
    unsigned __int128 sabs; __int128 ssgn; double srel;
    uint64_t nerr, nrel, npairs, wce;
    uint64_t hist[66]; uint64_t over[3];
    char pad[64];
} Acc;

static inline void lanes(const W *p, uint64_t *v)
{
    for (int l = 0; l < 64; l++) v[l] = 0;
    for (int j = 0; j < NCOL; j++) {
        W w = p[j];
        while (w) { int l = __builtin_ctzll(w); v[l] |= 1ULL << j; w &= w - 1; }
    }
}

static inline void tally(Acc *s, uint64_t prod, uint64_t got, double inv,
                         double *rel)
{
    int64_t e = (int64_t)got - (int64_t)prod;
    uint64_t ae = e < 0 ? (uint64_t)(-e) : (uint64_t)e;
    s->sabs += ae; s->ssgn += e; s->npairs++;
    if (e) s->nerr++;
    if (ae > s->wce) s->wce = ae;
    s->hist[ae ? 64 - __builtin_clzll(ae) : 0]++;
    if (prod) {
        double r = (double)ae * inv;
        *rel += r; s->nrel++;
        if (r > 1e-3) s->over[0]++;
        if (r > 1e-2) s->over[1]++;
        if (r > 1e-1) s->over[2]++;
    }
}

int main(int argc, char **argv)
{
    int nt = omp_get_max_threads();
    Acc *acc = calloc(nt, sizeof(Acc));
    const uint64_t NV = 1ULL << NB;
    if (argc < 2) {                                 /* exhaustive */
        double *invb = malloc(NV * sizeof(double));
        for (uint64_t b = 0; b < NV; b++) invb[b] = b ? 1.0 / (double)b : 0;
        static const W PAT[6] = {0xAAAAAAAAAAAAAAAAULL, 0xCCCCCCCCCCCCCCCCULL,
            0xF0F0F0F0F0F0F0F0ULL, 0xFF00FF00FF00FF00ULL,
            0xFFFF0000FFFF0000ULL, 0xFFFFFFFF00000000ULL};
        #pragma omp parallel for schedule(dynamic, 8)
        for (int64_t A = 0; A < (int64_t)NV; A++) {
            Acc *s = &acc[omp_get_thread_num()];
            W a[NIN], b[NIN], p[NCOL]; uint64_t v[64];
            for (int i = 0; i < NIN; i++) a[i] = ((A >> i) & 1) ? ~(W)0 : 0;
            double invA = A ? 1.0 / (double)A : 0, relA = 0;
            for (uint64_t B0 = 0; B0 < NV; B0 += 64) {
                for (int k = 0; k < NIN; k++)
                    b[k] = k < 6 ? PAT[k] : (((B0 >> k) & 1) ? ~(W)0 : 0);
                eval_block(a, b, p);
                lanes(p, v);
                for (int l = 0; l < 64; l++) {
                    uint64_t B = B0 + l;
                    tally(s, (uint64_t)A * B, v[l], invA * invb[B], &relA);
                }
            }
            s->srel += relA;
        }
    } else {                                        /* pairs file */
        FILE *f = fopen(argv[1], "rb");
        fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
        uint64_t np = (uint64_t)sz / 8;
        uint32_t *buf = malloc(sz);
        if (fread(buf, 1, sz, f) != (size_t)sz) return 2;
        fclose(f);
        #pragma omp parallel for schedule(static)
        for (int64_t blk = 0; blk < (int64_t)((np + 63) / 64); blk++) {
            Acc *s = &acc[omp_get_thread_num()];
            W a[NIN], b[NIN], p[NCOL]; uint64_t v[64]; double rel = 0;
            memset(a, 0, sizeof a); memset(b, 0, sizeof b);
            int cnt = (int)((np - blk * 64) < 64 ? (np - blk * 64) : 64);
            for (int l = 0; l < cnt; l++) {
                uint32_t A = buf[2 * (blk * 64 + l)], B = buf[2 * (blk * 64 + l) + 1];
                for (int i = 0; i < NIN; i++) {
                    a[i] |= (W)((A >> i) & 1) << l;
                    b[i] |= (W)((B >> i) & 1) << l;
                }
            }
            eval_block(a, b, p);
            lanes(p, v);
            for (int l = 0; l < cnt; l++) {
                uint32_t A = buf[2 * (blk * 64 + l)], B = buf[2 * (blk * 64 + l) + 1];
                uint64_t prod = (uint64_t)A * B;
                tally(s, prod, v[l], prod ? 1.0 / (double)prod : 0, &rel);
            }
            s->srel += rel;
        }
    }
    Acc t; memset(&t, 0, sizeof t);
    for (int i = 0; i < nt; i++) {
        t.sabs += acc[i].sabs; t.ssgn += acc[i].ssgn; t.srel += acc[i].srel;
        t.nerr += acc[i].nerr; t.nrel += acc[i].nrel; t.npairs += acc[i].npairs;
        if (acc[i].wce > t.wce) t.wce = acc[i].wce;
        for (int h = 0; h < 66; h++) t.hist[h] += acc[i].hist[h];
        for (int h = 0; h < 3; h++) t.over[h] += acc[i].over[h];
    }
    const uint64_t ND = 1ULL << NDEN;
    double den = (double)((ND - 1) * (ND - 1));
    printf("{\"npairs\": %llu, \"n_rel\": %llu, \"MED\": %.17g, \"NMED\": %.17g,"
           " \"MRED\": %.17g, \"ER\": %.17g, \"WCE\": %llu, \"bias\": %.17g,"
           " \"over\": [%llu, %llu, %llu], \"hist\": [",
           (unsigned long long)t.npairs, (unsigned long long)t.nrel,
           (double)t.sabs / t.npairs, (double)t.sabs / t.npairs / den,
           t.srel / t.nrel, (double)t.nerr / t.npairs,
           (unsigned long long)t.wce, (double)t.ssgn / t.npairs / den,
           (unsigned long long)t.over[0], (unsigned long long)t.over[1],
           (unsigned long long)t.over[2]);
    for (int h = 0; h < 66; h++)
        printf("%llu%s", (unsigned long long)t.hist[h], h < 65 ? ", " : "]}\n");
    return 0;
}
"""


def exact_error(tree, K, pairs=None, threads=None):
    """Error metrics of the netlist over all pairs, or over `pairs`."""
    tree.finish_exact()
    return _run(emit_c(tree, K), pairs, threads)


def aig_error(verilog, top="mult", incdirs=(), n=16, nb=None, pairs=None,
              threads=None, ports=("A", "B", "P")):
    """Error metrics of any Verilog multiplier with ports A, B (n bits) and P,
    over all operand pairs below 2**nb (nb=n-1 gives protocol P2)."""
    aag, amap = aig_from_verilog(verilog, top, incdirs)
    return _run(emit_c_aig(aag, amap, n, nb, *ports), pairs, threads)


def _run(src, pairs, threads):
    key = hashlib.sha1(src.encode()).hexdigest()[:16]
    os.makedirs(BUILD, exist_ok=True)
    exe = os.path.join(BUILD, f"exh_{key}" + (".exe" if os.name == "nt" else ""))
    if not os.path.exists(exe):
        cfile = os.path.join(BUILD, f"exh_{key}.c")
        with open(cfile, "w") as f:
            f.write(src)
        subprocess.run([CC, "-O3", "-march=native", "-fopenmp", cfile, "-o",
                        exe, "-lm"], check=True, capture_output=True)
    env = dict(os.environ)
    if threads:
        env["OMP_NUM_THREADS"] = str(threads)
    args = [exe]
    if pairs is not None:
        A, B = pairs
        arr = np.empty(2 * len(A), dtype=np.uint32)
        arr[0::2], arr[1::2] = A, B
        fd, pfile = tempfile.mkstemp(suffix=".bin", dir=BUILD)
        os.close(fd)
        arr.tofile(pfile)
        args.append(pfile)
    p = subprocess.run(args, check=True, capture_output=True, env=env)
    out = json.loads(p.stdout.decode())
    if pairs is not None:
        os.remove(pfile)
    return out
