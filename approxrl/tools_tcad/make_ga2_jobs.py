"""Per-budget GA again, in the environment of the final policy: the
simulated mask at slack 0.8 instead of the committed-error mask that its
first run inherited, and MRED estimated on the importance-weighted pairs.
(Without any mask it finds no feasible design at the tightest budget.)  The
first run is kept as ga_s0_kappa.*.

    python make_ga2_jobs.py <scratchpad> <approxrl dir>   ->  queue/ga3.json
"""
import json
import os
import sys

S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools").replace("\\", "/")
PD = os.path.join(S, "tcad", "pairs").replace("\\", "/")
Q = os.path.join(S, "tcad", "queue")


def flagged(name, line):
    flag = f"results/tcad/{name}.flag"
    return dict(name=name, cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", f"{line} && touch {flag}"])


jobs = [
    flagged("ga2-backup",
            "cp results/tcad/ga_s0.json results/tcad/ga_s0_kappa.json && "
            "rm -rf results/tcad/ga_s0_kappa_designs && "
            "cp -r results/tcad/ga_s0_designs results/tcad/ga_s0_kappa_designs"),
    flagged("ga3-run",
            f'python -u "{T}/run_search_win.py" --algo ga --budget 1200 '
            f"--seed 0 --cal-from runs/tcad/main_s0 --prefs ADP --mask sim --mask-slack 0.8 "
            f'--pairs "{PD}/pairs_eval.bin" --pairs15 "{PD}/pairs15_eval.bin" '
            f"--out results/tcad/ga_s0.json"),
    flagged("ga3-exh", f'python -u "{T}/run_exh_win.py" rows '
                       f"results/tcad/ga_s0.json"),
    flagged("ga3-glp", f'python -u "{T}/run_glp_win.py" rows '
                       f"results/tcad/ga_s0.json"),
]
json.dump(jobs, open(os.path.join(Q, "ga3.json"), "w"), indent=1)
for j in jobs:
    print(j["name"], "::", j["cmd"][2][:200])
