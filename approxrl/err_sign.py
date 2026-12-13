"""Sign of the error of the policy's and the rules' trees before compensation.

For the area--delay designs of a policy run and for every distinct rule tree,
the share of erroneous products that the tree overestimates (E > 0), on 2^20
uniform operand pairs with K = 0.  A truncated tree only underestimates, so
the constant that cancels its mean error also lowers its MED; a tree whose
errors are two-sided gains little from it.

    python err_sign.py [run_fmt [designs_dir]]  ->  results/tcad/err_sign.json

(default: sim08_s{} and designs; the revised protocol's candidates are in
designs_m125k8 of the continued runs sim08c_s{}).
"""

from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np

from env import TreeEnv, Query
from ppa import characterize, delay_table
from train import make_pairs
from tree import simulate

HERE = os.path.dirname(os.path.abspath(__file__))
TC = os.path.join(HERE, "results", "tcad")


def main():
    env = TreeEnv(16, delay_table(characterize()), make_pairs(16, 1 << 10, 1),
                  None, use_feas_mask=False)
    A, B = make_pairs(16, 1 << 20, 7)

    def pos_share(actions):
        env.reset(Query(1.0, 1.0, [1 / 3] * 3))
        for a in actions:
            env.step(a)
        env.t.finish_exact()
        E, _ = simulate(env.t, A, B)
        nz = E != 0
        return float(np.mean(E[nz] > 0)) if nz.any() else float("nan")

    run_fmt = sys.argv[1] if len(sys.argv) > 1 else "sim08_s{}"
    ddir = sys.argv[2] if len(sys.argv) > 2 else "designs"
    out = {"run": run_fmt, "designs": ddir}
    for s in (0, 1, 2):
        files = glob.glob(os.path.join(HERE, "runs", "tcad", run_fmt.format(s),
                                       ddir, "aprl_ADP_*.json"))
        out[f"rl_s{s}"] = [pos_share(json.load(open(f))["actions"])
                           for f in sorted(files)]
    rows = json.load(open(os.path.join(TC, "rules.json")))["rows"]
    seen, rules = set(), []
    for r in rows:
        key = tuple(r.get("actions") or ())
        if key and key not in seen:
            seen.add(key)
            rules.append(pos_share(r["actions"]))
    out["rules"] = rules
    with open(os.path.join(TC, "err_sign.json"), "w") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        if isinstance(v, list):
            print(k, len(v), "median share of overestimates:",
                  round(float(np.nanmedian(v)), 3))


if __name__ == "__main__":
    main()
