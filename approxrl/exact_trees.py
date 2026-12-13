"""Stage-based exact compressor trees (Dadda, Wallace) as reference designs.

They use the same EX3:2 / EX2:2 cell modules and the same behavioural CPA that
``tree.emit_verilog`` produces for our own designs, so a comparison isolates
the tree structure.  Optionally the k least-significant partial-product
columns are truncated and a static compensation constant K is added inside the
CPA; sweeping k gives the rule-based floor a learned generator has to beat.

    t = build("dadda", 16, trunc=12)
    K, P = best_K(t, A, B)                  # P: approximate products
    v = library_verilog() + "\\n" + t.verilog(K=K)
"""

from __future__ import annotations

import numpy as np

# Dadda's maximum column heights per stage
DADDA_SEQ = [2, 3, 4, 6, 9, 13, 19, 28, 42, 63, 94]


class StageTree:
    """Partial-product matrix reduced stage by stage with full/half adders."""

    def __init__(self, n, trunc=0):
        self.n, self.ncol, self.trunc = n, 2 * n, trunc
        self.cells = []          # (kind, input nets, sum net, carry net)
        self.nsig = 0
        self.stages = 0
        self.cols = [[] for _ in range(self.ncol)]
        for i in range(n):
            for k in range(n):
                if i + k >= trunc:
                    self.cols[i + k].append(f"pp_{i}_{k}")

    def _cell(self, kind, ins, j, nxt):
        s, c = f"n{self.nsig}", f"n{self.nsig + 1}"
        self.nsig += 2
        self.cells.append((kind, ins, s, c))
        nxt[j].append(s)
        if j + 1 < self.ncol:            # a carry out of column 2n-1 is a
            nxt[j + 1].append(c)         # 2n-bit overflow, as in tree.Tree

    def heights(self):
        return [len(c) for c in self.cols]

    def reduce_dadda(self):
        hmax = max(self.heights())
        for d in [d for d in DADDA_SEQ if d < hmax][::-1]:
            nxt = [[] for _ in range(self.ncol)]
            carries_in = [0] * (self.ncol + 1)
            for j in range(self.ncol):
                avail = list(self.cols[j])
                h = len(avail) + carries_in[j]
                while h > d:
                    if h - d >= 2 and len(avail) >= 3:
                        self._cell("FA", avail[:3], j, nxt)
                        avail, h = avail[3:], h - 2
                    else:
                        self._cell("HA", avail[:2], j, nxt)
                        avail, h = avail[2:], h - 1
                    carries_in[j + 1] += 1
                nxt[j].extend(avail)
            self.cols = nxt
            self.stages += 1
        return self

    def reduce_wallace(self):
        while max(self.heights()) > 2:
            nxt = [[] for _ in range(self.ncol)]
            for j in range(self.ncol):
                avail = list(self.cols[j])
                while len(avail) >= 3:
                    self._cell("FA", avail[:3], j, nxt)
                    avail = avail[3:]
                if len(avail) == 2 and len(self.cols[j]) > 2:
                    self._cell("HA", avail, j, nxt)
                    avail = []
                nxt[j].extend(avail)
            self.cols = nxt
            self.stages += 1
        return self

    # -- outputs -------------------------------------------------------------
    def verilog(self, K=0, top="mult"):
        """Same structure and CPA as tree.emit_verilog (needs the cell library
        from cells.library_verilog in front of it)."""
        n, ncol = self.n, self.ncol
        L = [f"module {top}(A, B, P);",
             f"  input [{n-1}:0] A;", f"  input [{n-1}:0] B;",
             f"  output [{2*n-1}:0] P;"]
        for i in range(n):
            for k in range(n):
                if i + k >= self.trunc:
                    L.append(f"  wire pp_{i}_{k} = A[{i}] & B[{k}];")
        for q in range(self.nsig):
            L.append(f"  wire n{q};")
        for u, (kind, ins, s, c) in enumerate(self.cells):
            mod = "cell_EX3_2" if kind == "FA" else "cell_EX2_2"
            L.append(f"  {mod} u{u}({', '.join(ins)}, {s}, {c});")
        r0 = [col[0] if len(col) > 0 else "1'b0" for col in self.cols]
        r1 = [col[1] if len(col) > 1 else "1'b0" for col in self.cols]
        L.append(f"  wire [{ncol-1}:0] row0 = {{{', '.join(reversed(r0))}}};")
        L.append(f"  wire [{ncol-1}:0] row1 = {{{', '.join(reversed(r1))}}};")
        kk = K & ((1 << ncol) - 1)
        L.append(f"  assign P = row0 + row1 + {ncol}'d{kk};")
        L.append("endmodule")
        return "\n".join(L)

    def evaluate(self, A, B, K=0, chunk=1 << 20):
        """Bit-level model of the netlist, returning 2n-bit products.

        Bits are kept as uint8 and the operands are processed in chunks so the
        memory stays bounded for millions of pairs."""
        A = np.asarray(A, dtype=np.uint64)
        B = np.asarray(B, dtype=np.uint64)
        out = np.empty_like(A)
        mask = np.uint64((1 << self.ncol) - 1)
        kk = np.uint64(K & ((1 << self.ncol) - 1))
        for lo in range(0, len(A), chunk):
            a, b = A[lo:lo + chunk], B[lo:lo + chunk]
            ab = [((a >> np.uint64(i)) & np.uint64(1)).astype(np.uint8)
                  for i in range(self.n)]
            bb = [((b >> np.uint64(k)) & np.uint64(1)).astype(np.uint8)
                  for k in range(self.n)]
            v = {f"pp_{i}_{k}": ab[i] & bb[k]
                 for i in range(self.n) for k in range(self.n)
                 if i + k >= self.trunc}
            for kind, ins, s, c in self.cells:
                tot = v[ins[0]] + v[ins[1]]
                if len(ins) == 3:
                    tot = tot + v[ins[2]]
                v[s] = tot & np.uint8(1)
                v[c] = tot >> np.uint8(1)
            acc = np.zeros(len(a), dtype=np.uint64)
            for j, col in enumerate(self.cols):
                for x in col[:2]:
                    acc += v[x].astype(np.uint64) << np.uint64(j)
            out[lo:lo + chunk] = (acc + kk) & mask
        return out


def build(kind, n, trunc=0):
    t = StageTree(n, trunc)
    return t.reduce_dadda() if kind == "dadda" else t.reduce_wallace()


def error_metrics(P, A, B, n):
    """NMED, MRED (AB = 0 excluded), error rate, mean error and WCE."""
    exact = A.astype(np.int64) * B.astype(np.int64)
    e = P.astype(np.int64) - exact
    nz = exact != 0
    return dict(NMED=float(np.mean(np.abs(e))) / float((2 ** n - 1) ** 2),
                MRED=float(np.mean(np.abs(e[nz]) / exact[nz])),
                ER=float(np.mean(e != 0)), bias=float(np.mean(e)),
                WCE=int(np.max(np.abs(e))))


def best_K(t, A, B):
    """Static compensation in {0, -E[e]} minimising MED after the 2n-bit
    wraparound, mirroring tree.compensation().  Returns (K, products)."""
    P0 = t.evaluate(A, B, 0)
    exact = A.astype(np.int64) * B.astype(np.int64)
    mask = np.uint64((1 << t.ncol) - 1)
    best = None
    for K in (0, int(round(-float(np.mean(P0.astype(np.int64) - exact))))):
        P = (P0 + np.uint64(K & ((1 << t.ncol) - 1))) & mask
        med = float(np.mean(np.abs(P.astype(np.int64) - exact)))
        if best is None or med < best[0]:
            best = (med, K, P)
    return best[1], best[2]
