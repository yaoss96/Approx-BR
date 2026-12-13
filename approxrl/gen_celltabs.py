"""Emit the cell-library tables of the paper straight from the implementation,
so the paper cannot drift away from the code."""

from __future__ import annotations

import json
import os

import numpy as np

from cells import (ACTIONS, TT42, TT32, TT22, APX42_NAMES, N_ACTIONS,
                   CELL_ACTIONS)

PAPER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "paper", "data")
os.makedirs(PAPER, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))

PRETTY42 = {
    "A": r"{[A]} Yang1 / Strollo3 / Pro1 / Pro5",
    "B": r"{[B]} Yang2 / Pro3 / Pro4",
    "C": r"{[C]} Lin / Pro2",
    "D": r"{[D]} Ha / Strollo1",
    "Yang3": "Yang3",
    "Strollo2": "Strollo2",
    "Momeni": "Momeni",
    "Venka": "Venkatachalam",
    "Akbar1": "Akbari1",
    "Akbar2": "Akbari2",
    "Sabetz": "Sabetzadeh",
    "Ahma": "Ahmadinejad",
    "Ranjbar1": "Ranjbar1",
    "Ranjbar2": "Ranjbar2",
    "Ranjbar3": "Ranjbar3",
}

SUM32 = {
    "A3-1": (r"$(a\oplus b)\vee c$", r"$\mathrm{maj}(a,b,c)$"),
    "A3-2": (r"$a\oplus b\oplus c$", r"$a\vee b$"),
    "A3-3": (r"$a\oplus b\oplus c$", r"$a\wedge b$"),
    "A3-4": (r"$a\vee b\vee c$", r"$a\wedge b$"),
    "A3-5": (r"$(a\vee b)\oplus c$", r"$a\wedge b$"),
    "A3-6": (r"$(a\vee b)\oplus c$", r"$a\vee b$"),
}


def char():
    p = os.path.join(HERE, "cell_char.json")
    return json.load(open(p)) if os.path.exists(p) else {}


# ---------------------------------------------------------------------------
# Compact algebraic form of each 4:2 truth table.
#
# A minimal sum of products runs to eight product terms for some of these
# functions, which is unreadable in a two-column table.  We instead search for
# the shortest expression over {AND, OR, XOR, complement} plus the threshold
# primitives T_k (1 iff at least k of a..d are 1), which is the natural
# vocabulary for a compressor: the exact 4:2 is simply S = a^b^c^d, C = T2.
# Every expression that reaches the paper is re-evaluated against the truth
# table it claims to describe (see _verify).
# ---------------------------------------------------------------------------

import re

_FULL = (1 << 16) - 1
_PC = [bin(m).count("1") for m in range(16)]
_VAR = {n: sum(1 << m for m in range(16) if (m >> i) & 1)
        for i, n in enumerate("abcd")}
_TH = {k: sum(1 << m for m in range(16) if _PC[m] >= k) for k in (2, 3, 4)}
_ATOM = re.compile(r"^(?:[a-d]'?|T[234]|[01])$")


def _par(e):
    return e if _ATOM.match(e) else "(" + e + ")"


def _shortest(rounds=4, keep=800):
    best = {}

    def put(t, e):
        if t not in best or len(e) < len(best[t]):
            best[t] = e

    for n, t in _VAR.items():
        put(t, n)
        put(_FULL ^ t, n + "'")
    for k, t in _TH.items():
        put(t, f"T{k}")
    put(sum(1 << m for m in range(16) if _PC[m] % 2), "a^b^c^d")
    put(0, "0")
    put(_FULL, "1")
    for _ in range(rounds):
        items = sorted(best.items(), key=lambda kv: len(kv[1]))[:keep]
        for t1, e1 in items:
            for t2, e2 in items:
                put(t1 & t2, _par(e1) + _par(e2))
                put(t1 | t2, _par(e1) + "+" + _par(e2))
                put(t1 ^ t2, _par(e1) + "^" + _par(e2))
    return best


def _eval(expr, m):
    env = {n: (m >> i) & 1 for i, n in enumerate("abcd")}
    for n in "abcd":
        env["N" + n] = 1 - env[n]
    env["P"], env["Q"], env["R"] = (int(_PC[m] >= k) for k in (2, 3, 4))
    s = expr.replace("T2", "P").replace("T3", "Q").replace("T4", "R")
    s = re.sub(r"([a-d])'", r"N\1", s).replace("^", "@")
    s = re.sub(r"(?<=[\w\)])(?=[\w\(])", "*", s)
    s = re.sub(r"N\*", "N", s).replace("@", "^").replace("+", "|")
    return eval(s, {}, env) & 1


def _verify(expr, target):
    return sum(1 << m for m in range(16) if _eval(expr, m)) == target


def expr42():
    """{name: (S_expr, C_expr)} with every expression verified."""
    best = _shortest()
    out = {}
    for name, tt in TT42.items():
        row = []
        for bit in (0, 1):
            t = sum(1 << m for m in range(16) if (tt[m] >> bit) & 1)
            e = best.get(t)
            if e is None or not _verify(e, t):
                raise AssertionError(f"no verified expression for {name} bit{bit}")
            row.append(e)
        out[name] = tuple(row)
    return out


def tex_expr(e):
    """Boolean expression -> LaTeX math."""
    e = e.replace("'", "@")
    e = re.sub(r"T([234])", r"\\mathrm{T}_\1", e)
    e = e.replace("^", r"\oplus ").replace("+", r"\vee ")
    e = re.sub(r"([a-d])@", r"\\bar{\1}", e)
    return "$" + e + "$"


def errstats(tt):
    err = [tt[i] - bin(i).count("1") for i in range(len(tt))]
    nz = [e for e in err if e]
    return len(nz), sum(err) / len(err), (min(nz) if nz else 0,
                                          max(nz) if nz else 0)


def tab32():
    ch = char()
    a0 = ch.get("EX3:2", {}).get("area", 1.0)
    d0 = ch.get("EX3:2", {}).get("delay", 1.0)
    L = [r"Exact & $a\oplus b\oplus c$ & $\mathrm{maj}(a,b,c)$ & 0 & "
         r"$+0.000$ & 1.00 & 1.00 \\", r"\midrule"]
    for i, (name, (s, c)) in enumerate(SUM32.items(), 1):
        ne, bias, _ = errstats(TT32[name])
        a = ch.get(name, {}).get("area", float("nan"))
        d = ch.get(name, {}).get("delay", float("nan"))
        L.append(f"C3-{i} & {s} & {c} & {ne} & ${bias:+.3f}$ & "
                 f"{a/a0:.2f} & {d/d0:.2f} \\\\")
    return "\n".join(L)


def tab42():
    ch = char()
    a0 = ch.get("EX4:2", {}).get("area", 1.0)
    d0 = ch.get("EX4:2", {}).get("delay", 1.0)
    ex = expr42()
    L = [r"Exact & $a\oplus b\oplus c\oplus d$ & $\mathrm{T}_2$ & 0 & "
         r"$+0.000$ & 1.00 & 1.00 \\", r"\midrule"]
    for i, name in enumerate(APX42_NAMES, 1):
        ne, bias, _ = errstats(TT42[name])
        s, c = ex[name]
        k = "AP42-" + name
        a = ch.get(k, {}).get("area", float("nan"))
        d = ch.get(k, {}).get("delay", float("nan"))
        L.append(f"C4-{i} & {tex_expr(s)} & {tex_expr(c)} & {ne} & "
                 f"${bias:+.3f}$ & {a/a0:.2f} & {d/d0:.2f} \\\\")
    return "\n".join(L)


def realisation_map():
    """C4-x -> the published designs that share that truth table."""
    return {f"C4-{i}": PRETTY42[n] for i, n in enumerate(APX42_NAMES, 1)}


# Complete table floats: \input of bare rows *into* a tabular breaks under
# some TeX distributions, so each generated file is a self-contained float that
# the paper includes at top level.
T32 = r"""\begin{table}[t]
\caption{Approximate $3$:$2$ cells, derived from the exact full adder.
$A_\mathrm{n}$, $D_\mathrm{n}$ normalised to that adder in Nangate45.}
\label{tab:32}
\centering\footnotesize
\setlength{\tabcolsep}{3.0pt}
\begin{tabular}{lllcccc}
\toprule
ID & $s$ & $c_\mathrm{out}$ & \#err & bias & $A_\mathrm{n}$ & $D_\mathrm{n}$\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""

T42 = r"""\begin{table}[t]
\caption{Approximate $4$:$2$ cells from the catalogue of \cite{ref:kongli}.
$\mathrm{T}_k$ is $1$ when at least $k$ of $a..d$ are $1$.}
\label{tab:42}
\centering\scriptsize
\setlength{\tabcolsep}{2.0pt}
\begin{tabular}{llccccc}
\toprule
ID & $s$ & $c_\mathrm{out}$ & \#err & bias & $A_\mathrm{n}$ & $D_\mathrm{n}$\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


def main():
    with open(os.path.join(PAPER, "tab32.tex"), "w") as f:
        f.write(T32.replace("@@ROWS@@", tab32()))
    with open(os.path.join(PAPER, "tab42.tex"), "w") as f:
        f.write(T42.replace("@@ROWS@@", tab42()))
    ch = char()
    meta = dict(n_actions=N_ACTIONS, n_cells=len(CELL_ACTIONS),
                n_apx=sum(1 for a in ACTIONS if a.kind == "apx"),
                n_apx42=len(TT42), n_apx32=len(TT32), n_apx22=len(TT22),
                characterised=len(ch))
    with open(os.path.join(PAPER, "cellmeta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(json.dumps(meta, indent=1))
    print("\n-- 3:2 --\n" + tab32())
    print("\n-- 4:2 --\n" + tab42())


if __name__ == "__main__":
    main()
