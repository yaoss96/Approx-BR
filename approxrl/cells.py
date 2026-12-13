"""Compressor cell library for Approx-RL.

Every cell is defined by an exact truth table over its inputs, so that both the
functional simulator and the emitted Verilog derive from a single source of
truth.  Technology mapping is left to Yosys/ABC, which gives every cell in the
library the same optimisation effort (a requirement for a fair comparison).

Conventions
-----------
* A cell sitting in column ``j`` consumes ``k`` bits of weight ``2**j`` and
  produces a *sum* bit of weight ``2**j`` plus one or two *carry* bits of weight
  ``2**(j+1)``.
* ``local error`` of a cell = (weighted value it emits) - (weighted value it
  consumed), expressed in units of ``2**j``.  For every exact cell this is 0.
  This is the quantity the simulator accumulates (see sim.py); it is what makes
  the error computation exact without reconstructing the final product.

The 15 approximate 4:2 truth tables are transcribed from Table II of

  T. Kong and S. Li, "Design and Analysis of Approximate 4-2 Compressors for
  High-Accuracy Multipliers", IEEE TVLSI 29(10):1771-1781, 2021.

Transcription was verified by the invariant CS_value == popcount(input) + E for
all 16 rows of all 15 columns (see tools/verify_tt.py).
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# 4:2 approximate compressors.  Index of the tuple is x4x3x2x1 read as an
# integer (x1 = LSB of the index).  The value stored is CS interpreted as
# 2*Carry + Sum, i.e. the numeric value the compressor emits.
# ---------------------------------------------------------------------------

TT42 = {
    # -- high-accuracy family (Fig. 1 of Kong & Li) -------------------------
    # class [A]: Yang1, Strollo3, Pro1, Pro5   (single error, at 1111)
    "A":        [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 3],
    # class [B]: Yang2, Pro3, Pro4             (+1 at 1100, -1 at 1111)
    "B":        [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 3, 3, 3, 3],
    # Yang3
    "Yang3":    [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 3, 2, 2, 3],
    # class [C]: Lin, Pro2                     (-2 at 1111)
    "C":        [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 2, 3, 3, 2],
    # class [D]: Ha, Strollo1                  (always <= exact)
    "D":        [0, 1, 1, 2, 1, 2, 2, 3, 1, 2, 2, 3, 1, 2, 2, 3],
    # Strollo2
    "Strollo2": [0, 1, 1, 2, 1, 2, 2, 2, 1, 2, 2, 3, 2, 3, 3, 3],
    # -- low-accuracy family (Fig. 2 of Kong & Li) --------------------------
    "Momeni":   [1, 1, 1, 1, 1, 2, 2, 3, 1, 2, 2, 3, 1, 3, 3, 3],
    "Venka":    [0, 1, 1, 2, 1, 1, 1, 3, 1, 1, 1, 3, 2, 3, 3, 3],
    "Akbar1":   [0, 1, 1, 0, 1, 1, 1, 1, 3, 3, 3, 3, 2, 3, 3, 2],
    "Akbar2":   [0, 1, 1, 2, 1, 1, 1, 3, 1, 3, 3, 3, 2, 3, 3, 2],
    "Sabetz":   [1, 1, 1, 1, 1, 3, 1, 3, 1, 3, 1, 3, 3, 3, 3, 3],
    "Ahma":     [0, 1, 1, 1, 1, 3, 3, 3, 1, 3, 3, 3, 1, 3, 3, 3],
    "Ranjbar1": [0, 2, 2, 2, 1, 2, 2, 3, 1, 2, 2, 3, 1, 3, 3, 3],
    "Ranjbar2": [0, 1, 2, 2, 2, 2, 2, 3, 1, 1, 2, 3, 2, 3, 3, 3],
    "Ranjbar3": [0, 2, 1, 2, 2, 2, 2, 3, 1, 2, 1, 3, 2, 3, 3, 3],
}

APX42_NAMES = list(TT42.keys())

# ---------------------------------------------------------------------------
# 3:2 approximate compressors, derived automatically from the exact full-adder
# equations  s = a^b^c ,  cout = maj(a,b,c)  by single-gate relaxation:
#   * XOR -> OR at either level of the sum tree
#   * maj -> {a&b, a|b}
# All relaxation pairs are enumerated, duplicates and functions dominated in
# both mean |error| and gate cost are dropped; six variants survive.
# See tools/derive_32.py for the generator that produces this table.
# ---------------------------------------------------------------------------

def _tt32(sum_fn, car_fn):
    return [2 * car_fn(a, b, c) + sum_fn(a, b, c)
            for i in range(8)
            for a, b, c in [((i >> 2) & 1, (i >> 1) & 1, i & 1)]]


_MAJ = lambda a, b, c: (a & b) | (b & c) | (a & c)

TT32 = {
    "A3-1": _tt32(lambda a, b, c: (a ^ b) | c, _MAJ),
    "A3-2": _tt32(lambda a, b, c: a ^ b ^ c, lambda a, b, c: a | b),
    "A3-3": _tt32(lambda a, b, c: a ^ b ^ c, lambda a, b, c: a & b),
    "A3-4": _tt32(lambda a, b, c: a | b | c, lambda a, b, c: a & b),
    "A3-5": _tt32(lambda a, b, c: (a | b) ^ c, lambda a, b, c: a & b),
    "A3-6": _tt32(lambda a, b, c: (a | b) ^ c, lambda a, b, c: a | b),
}

APX32_NAMES = list(TT32.keys())

# 2:2 approximate half adder: s = a|b, c = a&b (single +1 error at 11)
TT22 = {"A2-1": [0, 1, 1, 3]}
APX22_NAMES = list(TT22.keys())


# ---------------------------------------------------------------------------
# Action space
# ---------------------------------------------------------------------------

class CellSpec:
    """Static description of one placeable cell type."""

    __slots__ = ("name", "arity", "kind", "tt", "n_carry", "err")

    def __init__(self, name, arity, kind, tt, n_carry):
        self.name = name
        self.arity = arity        # bits consumed from the active column
        self.kind = kind          # 'exact' | 'apx' | 'drop' | 'advance'
        self.tt = tt              # truth table (list of emitted values) or None
        self.n_carry = n_carry    # carry bits pushed into column j+1
        if tt is None:
            self.err = None
        else:
            self.err = [tt[i] - bin(i).count("1") for i in range(len(tt))]

    @property
    def n_err_rows(self):
        return 0 if self.err is None else sum(1 for e in self.err if e != 0)

    @property
    def mean_err(self):
        if self.err is None:
            return 0.0
        return sum(self.err) / len(self.err)

    def __repr__(self):
        return f"<Cell {self.name} arity={self.arity} kind={self.kind}>"


def _exact_tt(k):
    """Exact k-bit counter truth table (value emitted == value consumed)."""
    return [bin(i).count("1") for i in range(1 << k)]


def build_actions():
    """Return the ordered list of CellSpec that forms the action space."""
    acts = []
    # exact cells -----------------------------------------------------------
    acts.append(CellSpec("EX2:2", 2, "exact", _exact_tt(2), 1))   # half adder
    acts.append(CellSpec("EX3:2", 3, "exact", _exact_tt(3), 1))   # full adder
    # exact 4:2 compressor == 5 inputs -> sum + carry + cout (two chained FAs)
    acts.append(CellSpec("EX4:2", 5, "exact", _exact_tt(5), 2))
    # approximate cells ------------------------------------------------------
    acts.append(CellSpec("A2-1", 2, "apx", TT22["A2-1"], 1))
    for n in APX32_NAMES:
        acts.append(CellSpec(n, 3, "apx", TT32[n], 1))
    for n in APX42_NAMES:
        acts.append(CellSpec("AP42-" + n, 4, "apx", TT42[n], 1))
    # structural actions -----------------------------------------------------
    # DROP1 removes the latest-arriving bit of the active column; DROPALL
    # truncates the column outright.  Advancing to the next column is implicit
    # (a column is left as soon as its height reaches 2).
    acts.append(CellSpec("DROP1", 0, "drop1", None, 0))
    acts.append(CellSpec("DROPALL", 0, "dropall", None, 0))
    return acts


ACTIONS = build_actions()
ACTION_INDEX = {a.name: i for i, a in enumerate(ACTIONS)}
N_ACTIONS = len(ACTIONS)

# Indices used repeatedly by the environment / masking code
IDX_DROP1 = ACTION_INDEX["DROP1"]
IDX_DROPALL = ACTION_INDEX["DROPALL"]
CELL_ACTIONS = [i for i, a in enumerate(ACTIONS) if a.kind in ("exact", "apx")]
ARITY = [a.arity for a in ACTIONS]
IS_APX = [a.kind == "apx" for a in ACTIONS]


# ---------------------------------------------------------------------------
# Verilog emission for one cell (a truth-table lookup; ABC maps it)
# ---------------------------------------------------------------------------

def cell_verilog(spec: CellSpec) -> str:
    """Emit a combinational Verilog module implementing `spec`."""
    k = spec.arity
    nout = 1 + spec.n_carry            # sum + carry bits
    ins = ", ".join(f"x{i}" for i in range(k))
    lines = [f"module cell_{_vname(spec.name)}({ins}, s, c);",
             f"  input {ins};",
             f"  output s;",
             (f"  output [{spec.n_carry-1}:0] c;" if spec.n_carry > 1
              else "  output c;"),
             f"  reg [{nout-1}:0] o;",
             f"  always @(*) case ({{{', '.join(f'x{i}' for i in range(k-1, -1, -1))}}})"]
    for i, v in enumerate(spec.tt):
        lines.append(f"    {k}'d{i}: o = {nout}'b{_encode(v, spec.n_carry)};")
    lines.append(f"    default: o = {nout}'b{'0'*nout};")
    lines.append("  endcase")
    lines.append("  assign s = o[0];")
    if spec.n_carry > 1:
        lines.append(f"  assign c = o[{nout-1}:1];")
    else:
        lines.append("  assign c = o[1];")
    lines.append("endmodule")
    return "\n".join(lines)


def _encode(v: int, n_carry: int) -> str:
    """Encode the emitted value v as {carries, sum}.

    All carry bits leave the cell into the *same* column (j+1) and therefore
    carry equal weight, so a cell with two carry outputs must emit them in
    redundant (thermometer) form -- 0, 1, 2 -> 00, 01, 11 -- not as a binary
    number.  Getting this wrong makes the exact 4:2 compressor arithmetically
    incorrect in Verilog while the behavioural model stays right, which is
    exactly the kind of divergence validate.py exists to catch.
    """
    s = v & 1
    c = v >> 1
    assert 0 <= c <= n_carry, (v, n_carry)
    # Fill from the LSB so that carry bit 0 is the OR and carry bit 1 the AND
    # of the two internal full-adder carries -- matching tree.simulate().  The
    # sum is the same either way, but the per-bit identity is not, and a
    # downstream approximate cell consumes individual bits.
    return ("0" * (n_carry - c) + "1" * c) + str(s)


def _vname(name: str) -> str:
    return name.replace(":", "_").replace("-", "_")


def library_verilog() -> str:
    return "\n\n".join(cell_verilog(a) for a in ACTIONS
                       if a.kind in ("exact", "apx"))


if __name__ == "__main__":
    print(f"{N_ACTIONS} actions "
          f"({len(CELL_ACTIONS)} cell types + DROP + ADVANCE)")
    for a in ACTIONS:
        if a.tt is not None:
            print(f"  {a.name:14s} arity={a.arity} kind={a.kind:5s} "
                  f"err_rows={a.n_err_rows:2d}/{len(a.tt):2d} "
                  f"mean_err={a.mean_err:+.3f}")
