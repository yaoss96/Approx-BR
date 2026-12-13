"""Characterize the published inexact full adders InXA1 and InXA3 (Almurib,
Kumar and Lombardi, DATE 2016, Table 1) in the flow of our cell library, next
to EX3:2 and A3-1 (= InXA2) as consistency checks against cell_char.json.

    python char_inxa.py results/tcad/char_inxa.json
"""

from __future__ import annotations

import json
import sys
from types import SimpleNamespace

import synth
from cells import ACTION_INDEX, ACTIONS, cell_verilog


def maj(a, b, c):
    return int(a + b + c >= 2)


def spec(name, f):
    """Truth table indexed by {x2, x1, x0}; c = x2 plays the carry-in."""
    tt, err = [], []
    for i in range(8):
        a, b, c = i & 1, (i >> 1) & 1, (i >> 2) & 1
        s, co = f(a, b, c)
        tt.append(s + 2 * co)
        err.append(s + 2 * co - (a + b + c))
    return SimpleNamespace(name=name, arity=3, n_carry=1, tt=tt, err=err)


def main():
    cells = [spec("InXA1", lambda a, b, c: (a ^ b ^ c, c)),
             spec("InXA3", lambda a, b, c: (1 - maj(a, b, c), maj(a, b, c))),
             spec("InXA2", lambda a, b, c: ((a ^ b) | c, maj(a, b, c))),
             ACTIONS[ACTION_INDEX["EX3:2"]], ACTIONS[ACTION_INDEX["A3-1"]]]
    out = {}
    for c in cells:
        top = "cell_" + c.name.replace(":", "_").replace("-", "_")
        r = synth.synth(cell_verilog(c), top=top, tag="char_" + c.name)
        e = list(c.err) if getattr(c, "err", None) is not None else None
        out[c.name] = dict(area=r["area"], delay=r.get("delay"),
                           power=r.get("p_total"), n_gates=r.get("n_gates"),
                           tt=list(c.tt), err=e,
                           mean_err=sum(e) / 8 if e else None,
                           mean_abs_err=sum(abs(x) for x in e) / 8 if e else None)
        print(c.name, out[c.name], flush=True)
    with open(sys.argv[1], "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
