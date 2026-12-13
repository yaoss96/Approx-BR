"""GPU (PyTorch) version of exhaustive.aig_error: the same and-inverter graph,
the same bit-sliced evaluation and the same statistics, computed on CUDA so a
busy CPU is left alone.  exhaustive.py is the reference; this module must
reproduce its results exactly (tests compare the two).

    from exhaustive import aig_from_verilog
    m = aig_error_gpu(*aig_from_verilog(src), n=16)
"""

from __future__ import annotations

import numpy as np
import torch

PAT = [0xAAAAAAAAAAAAAAAA, 0xCCCCCCCCCCCCCCCC, 0xF0F0F0F0F0F0F0F0,
       0xFF00FF00FF00FF00, 0xFFFF0000FFFF0000, 0xFFFFFFFF00000000]


def _s64(x):
    """uint64 constant as the int64 torch stores."""
    return x - (1 << 64) if x >= 1 << 63 else x


from exhaustive import parse_aag  # noqa: E402


_JIT = {}


def _kernel_src(inmap, gates, outs, n, nb, pa):
    """One CUDA function per design: a thread evaluates the whole AIG for one
    operand A and 64 consecutive B, and returns that block's statistics."""
    def lit(x):
        if x < 2:
            return "~0ULL" if x == 1 else "0ULL"
        return f"(~v{x >> 1})" if x & 1 else f"v{x >> 1}"

    # The enumerated width nb is an input (operand bits at or above it are
    # zero), so one compiled kernel serves both protocols.
    L = ["template <typename T> void aprl_exh(T a_, T b_, T nb_, T& sabs, "
         "T& ssgn, T& srel, T& nerr, T& wce, T& c1, T& c2, T& c3) {",
         "typedef unsigned long long U;",
         "U A = (U)a_; U B0 = (U)b_ * 64ULL; int NBV = (int)nb_;"]
    for var, (port, bit) in sorted(inmap.items()):
        if port == pa:
            L.append(f"U v{var} = ((A >> {bit}) & 1ULL) ? ~0ULL : 0ULL;")
        elif bit < 6:
            L.append(f"U v{var} = {bit} < NBV ? {PAT[bit]}ULL : 0ULL;")
        else:
            L.append(f"U v{var} = ({bit} < NBV && ((B0 >> {bit}) & 1ULL))"
                     f" ? ~0ULL : 0ULL;")
    for lhs, r0, r1 in gates:
        L.append(f"U v{lhs >> 1} = {lit(r0)} & {lit(r1)};")
    for j, x in enumerate(outs):
        L.append(f"U p{j} = {lit(x)};")
    got = " | ".join(f"(((p{j} >> l) & 1ULL) << {j})" for j in range(2 * n))
    L += ["double s_abs = 0, s_sgn = 0, s_rel = 0, n_e = 0, w_c = 0, "
          "k1 = 0, k2 = 0, k3 = 0;",
          "for (int l = 0; l < 64; l++) {",
          f"  U got = {got};",
          "  U prod = A * (B0 + (U)l);",
          "  long long e = (long long)got - (long long)prod;",
          "  double ae = e < 0 ? -(double)e : (double)e;",
          "  s_abs += ae; s_sgn += (double)e; if (e) n_e += 1;",
          "  if (ae > w_c) w_c = ae;",
          "  if (prod) { double r = ae / (double)prod; s_rel += r;",
          "    if (r > 1e-3) k1 += 1; if (r > 1e-2) k2 += 1;"
          " if (r > 1e-1) k3 += 1; }",
          "}",
          "sabs = s_abs; ssgn = s_sgn; srel = s_rel; nerr = n_e; wce = w_c;",
          "c1 = k1; c2 = k2; c3 = k3;", "}"]
    return "\n".join(L)


@torch.no_grad()
def aig_error_jit(aag, amap, n=16, nb=None, chunk_a=2048, device="cuda",
                  ports=("A", "B", "P")):
    """Compiled-kernel version (NVRTC through torch.cuda.jiterator); the
    statistics are those of exhaustive.c except the |error| histogram."""
    nb = n if nb is None else nb
    pa, pb, pp = ports
    inmap, gates, outs = parse_aag(aag, amap, n, pa, pb, pp)
    src = _kernel_src(inmap, gates, outs, n, nb, pa)
    fn = _JIT.get(src)
    if fn is None:
        fn = _JIT[src] = torch.cuda.jiterator._create_multi_output_jit_fn(
            src, num_outputs=8)
    dev = torch.device(device)
    NV, nblk = 1 << nb, (1 << nb) // 64
    bb = torch.arange(nblk, dtype=torch.float64, device=dev).view(1, -1)
    nbt = torch.tensor(float(nb), dtype=torch.float64, device=dev)
    sabs = ssgn = nerr = c1 = c2 = c3 = 0
    srel, wce = 0.0, 0
    for a0 in range(0, NV, chunk_a):
        aa = torch.arange(a0, min(NV, a0 + chunk_a), dtype=torch.float64,
                          device=dev).view(-1, 1)
        o = fn(aa.expand(-1, nblk).contiguous(), bb.expand(len(aa), -1)
               .contiguous(), nbt.expand(len(aa), nblk))
        # every partial is an exact integer below 2**53; sum them as int64
        sabs += int(o[0].to(torch.int64).sum())
        ssgn += int(o[1].to(torch.int64).sum())
        srel += float(o[2].sum())
        nerr += int(o[3].to(torch.int64).sum())
        wce = max(wce, int(o[4].max()))
        c1 += int(o[5].to(torch.int64).sum())
        c2 += int(o[6].to(torch.int64).sum())
        c3 += int(o[7].to(torch.int64).sum())
    npairs = NV * NV
    nrel = (NV - 1) * (NV - 1)
    den = float(((1 << n) - 1) ** 2)
    return dict(npairs=npairs, n_rel=nrel, MED=sabs / npairs,
                NMED=sabs / npairs / den, MRED=srel / nrel,
                ER=nerr / npairs, WCE=wce, bias=ssgn / npairs / den,
                over=[c1, c2, c3])


@torch.no_grad()
def aig_error_gpu(aag, amap, n=16, nb=None, chunk_a=256, lanes_per=8,
                  device="cuda", ports=("A", "B", "P")):
    nb = n if nb is None else nb
    pa, pb, pp = ports
    inmap, gates, outs = parse_aag(aag, amap, n, pa, pb, pp)
    dev = torch.device(device)
    NV = 1 << nb
    nblk = NV // 64
    # last use of every variable, so dead intermediate words can be freed
    # (inputs and outputs are kept)
    last = {}
    for gi, (lhs, r0, r1) in enumerate(gates):
        last[r0 >> 1] = gi
        last[r1 >> 1] = gi
    for x in outs:
        last.pop(x >> 1, None)
    ONES = torch.tensor(-1, dtype=torch.int64, device=dev)
    blk = torch.arange(nblk, dtype=torch.int64, device=dev)
    bwords = []
    for k in range(n):
        if k >= nb:
            bwords.append(torch.zeros(1, nblk, dtype=torch.int64, device=dev))
        elif k < 6:
            bwords.append(torch.full((1, nblk), _s64(PAT[k]),
                                     dtype=torch.int64, device=dev))
        else:
            bwords.append((((blk * 64) >> k) & 1).neg().view(1, nblk))
    lane = torch.arange(64, dtype=torch.int64, device=dev)
    bval = (blk.view(nblk, 1) * 64 + lane.view(1, 64))          # (nblk, 64)
    jj = torch.arange(2 * n, dtype=torch.int64, device=dev).view(-1, 1, 1, 1)
    edges = 2.0 ** torch.arange(0, 66, dtype=torch.float64, device=dev)
    tot = dict(sabs=0, ssgn=0, srel=0.0, nerr=0, nrel=0, npairs=0, wce=0,
               over=np.zeros(3, dtype=np.int64),
               hist=np.zeros(66, dtype=np.int64))
    for a0 in range(0, NV, chunk_a):
        ca = min(chunk_a, NV - a0)
        av = torch.arange(a0, a0 + ca, dtype=torch.int64, device=dev)
        v = {}
        for var, (port, bit) in inmap.items():
            if port == pa:
                v[var] = ((av >> bit) & 1).neg().view(ca, 1)
            else:
                v[var] = bwords[bit]

        def lit(x):
            if x < 2:
                return ONES if x == 1 else torch.zeros((), dtype=torch.int64,
                                                       device=dev)
            w = v[x >> 1]
            return ~w if x & 1 else w

        for gi, (lhs, r0, r1) in enumerate(gates):
            v[lhs >> 1] = lit(r0) & lit(r1)
            for r in (r0 >> 1, r1 >> 1):
                if last.get(r) == gi and r not in inmap:
                    v.pop(r, None)
        p = torch.stack([lit(x).expand(ca, nblk) for x in outs])  # (2n,ca,nblk)
        del v
        aval = av.view(ca, 1, 1)
        for l0 in range(0, 64, lanes_per):
            ln = lane[l0:l0 + lanes_per].view(1, 1, 1, -1)
            bits = (p.unsqueeze(-1) >> ln) & 1                   # (2n,ca,nblk,L)
            got = (bits << jj).sum(0)                            # (ca,nblk,L)
            prod = aval * bval[:, l0:l0 + lanes_per].view(1, nblk, -1)
            e = got - prod
            ae = e.abs()
            tot["sabs"] += int(ae.sum())
            tot["ssgn"] += int(e.sum())
            tot["nerr"] += int((e != 0).sum())
            tot["npairs"] += e.numel()
            tot["wce"] = max(tot["wce"], int(ae.max()))
            nz = prod != 0
            r = ae[nz].double() / prod[nz].double()
            tot["srel"] += float(r.sum())
            tot["nrel"] += int(nz.sum())
            for h, thr in enumerate((1e-3, 1e-2, 1e-1)):
                tot["over"][h] += int((r > thr).sum())
            idx = torch.bucketize(ae.double().flatten(), edges, right=True)
            idx = torch.where(ae.flatten() == 0, torch.zeros_like(idx), idx)
            tot["hist"] += torch.bincount(idx, minlength=66)[:66].cpu().numpy()
    den = float(((1 << n) - 1) ** 2)
    return dict(npairs=tot["npairs"], n_rel=tot["nrel"],
                MED=tot["sabs"] / tot["npairs"],
                NMED=tot["sabs"] / tot["npairs"] / den,
                MRED=tot["srel"] / tot["nrel"],
                ER=tot["nerr"] / tot["npairs"], WCE=tot["wce"],
                bias=tot["ssgn"] / tot["npairs"] / den,
                over=tot["over"].tolist(), hist=tot["hist"].tolist())
