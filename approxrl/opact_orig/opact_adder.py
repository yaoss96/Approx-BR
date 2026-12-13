"""The final adder of an OPACT design (the authors' generated
Multiplier_KoggeStone module) replaced by the one the other families end in.

The generator packs the two output rows of the compressor tree column by
column, least significant first, into OutBits_ct, and its Kogge-Stone adder
reads each column through one PG generator: PG_Generator0<k>_p = OutBits_ct[a]
for a column of one bit, PG_Generator1<k>_p = (OutBits_ct[a] ^ OutBits_ct[b])
for a column of two.  Sorting the generators by their first bit gives the
columns in order; the output is then assigned row0 + row1 and the adder's
logic is left unconnected (removed by synthesis).
"""
import re

PG = re.compile(r"assign KoggeStone0_PG_Generator\d+_p = "
                r"\(?OutBits_ct\[(\d+)\](?: \^ OutBits_ct\[(\d+)\])?\)?;")
OUT = "assign OUTS = KoggeStone0_outs_vec;"


def columns(src):
    cols = []
    for m in PG.finditer(src):
        a, b = int(m.group(1)), m.group(2)
        cols.append((a, int(b)) if b is not None else (a,))
    cols.sort()
    flat = [i for c in cols for i in c]
    width = int(re.search(r"wire \[(\d+):0\] OutBits_ct;", src).group(1)) + 1
    assert flat == list(range(width)), "tree outputs not packed by column"
    return cols


def with_adder(src, n=16):
    """The design with OUTS = row0 + row1 (an exact adder, as the Kogge-Stone
    one); raises if the generated module does not have the expected form."""
    cols = columns(src)
    assert src.count(OUT) == 1
    w = 2 * n
    r0 = ["OutBits_ct[%d]" % c[0] for c in cols]
    r1 = ["OutBits_ct[%d]" % c[1] if len(c) == 2 else "1'b0" for c in cols]
    assert len(cols) <= w
    pad = ["1'b0"] * (w - len(cols))
    row0 = "{" + ", ".join(pad + r0[::-1]) + "}"
    row1 = "{" + ", ".join(pad + r1[::-1]) + "}"
    return src.replace(OUT, f"assign OUTS = {row0} + {row1};")
