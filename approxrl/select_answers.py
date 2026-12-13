"""One answer per query from a run_eval.py result with several synthesized
candidates per query (--topk): the cheapest candidate, in the synthesized
cost of the query's preference, that meets the budget on all operand pairs.
A query none of whose candidates meets it keeps the candidate run_eval.py
selected, for run_repair.py to repair.

    python select_answers.py results/tcad/x.json runs/tcad/x/designs \\
        results/tcad/x_answers.json
"""

from __future__ import annotations

import json
import os
import sys

import run_exhaustive as RX


def main():
    res, ddir, out = sys.argv[1:4]
    with open(res) as f:
        rows = json.load(f)
    cache = RX._load_cache()
    queries = {}
    for r in rows:
        queries.setdefault((r["pref"], f"{r['eps']:.6e}"), []).append(r)
    answers, n_ok = [], 0
    for key, cands in queries.items():
        ok = []
        for r in cands:
            if not r.get("netlist"):
                continue
            with open(os.path.join(ddir, r["netlist"])) as f:
                ex = RX.evaluate(f.read(), cache)
            if ex["P1"]["MRED"] <= r["eps"]:
                ok.append(r)
        if ok:
            pick = min(ok, key=lambda r: r["cost_real"])
            n_ok += 1
        else:
            pick = next((r for r in cands if r.get("selected")), cands[0])
        answers.append(dict(pick, n_exh_feasible=len(ok)))
    RX._save_cache(cache)
    with open(out, "w") as f:
        json.dump(answers, f, indent=1)
    print(f"{len(answers)} queries, {n_ok} answered by a candidate that meets "
          f"its budget on all operand pairs")


if __name__ == "__main__":
    main()
