"""NSGA-II with as many evaluations as the continued policies have training
episodes (10240), seeded with the rule designs (three seeds) and then
unseeded (three seeds), otherwise as the NSGA-II runs of the comparison: the
search with its own calibration, the 64 queries of the grid answered from
its archive, the exhaustive pass, the K=0 twins of its compensated designs
and their exhaustive pass.

    python make_nsgar10k_jobs.py <scratchpad> <approxrl dir>
        ->  queue/nsgar10k.json
"""
import json
import os
import sys

S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
Q = os.path.join(S, "tcad", "queue")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")


def q(c):
    return '"' + c.replace("\\", "/") + '"'


jobs = []
for seeded in (True, False):
    for s in (0, 1, 2):
        fam = "nsga2r10k" if seeded else "nsga2u10k"
        name = f"{fam}_s{s}"
        res, ddir = f"results/tcad/{name}.json", f"results/tcad/{name}_designs"
        tw = f"results/tcad/ktwins_{name}.json"
        search = ["python", "-u", os.path.join(T, "run_search_win.py"),
                  "--algo", "nsga2", "--budget", "10240", "--pop", "64",
                  "--seed", str(s), "--pairs", P1, "--pairs15", P2]
        if seeded:
            search += ["--seed-rules", "results/tcad/rules.json"]
        steps = [
            search + ["--out", res],
            ["python", "-u", os.path.join(T, "run_exh_win.py"), "rows",
             f"{res}@{ddir}"],
            ["python", "-u", os.path.join(T, "run_ktwins_win.py"), tw,
             f"{fam}:{s}={res}@{ddir}"],
            ["python", "-u", os.path.join(T, "run_exh_win.py"), "rows",
             f"{tw}@{os.path.splitext(tw)[0]}_designs"],
        ]
        flag = f"results/tcad/{name}.flag"
        line = " && ".join(" ".join(q(c) for c in st) for st in steps)
        jobs.append(dict(name=name, cwd=R, done=os.path.join(R, flag),
                         cmd=["bash", "-c", line + f" && touch {flag}"]))
json.dump(jobs, open(os.path.join(Q, "nsgar10k.json"), "w"), indent=1)
for j in jobs:
    print(j["name"])
