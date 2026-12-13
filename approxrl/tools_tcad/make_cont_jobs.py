"""Continued training: each 5120-episode policy trained for 5120 more
episodes (same configuration, weights, multiplier network, kappa and
calibration carried over), then queried with the revised protocol for both
preferences, each query set followed by its exhaustive pass.

    python make_cont_jobs.py <scratchpad> <approxrl dir>  ->  queue/cont.json
"""
import json
import os
import sys

S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
Q = os.path.join(S, "tcad", "queue")
TE = os.path.join(T, "train_eval.py")
EVW = os.path.join(T, "run_eval_win.py")
EXH = os.path.join(T, "run_exh_win.py")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
train = ["--episodes", "5120", "--ep-per-iter", "32", "--nenv", "16",
         "--max-synth", "400", "--sim-pairs", "65536", "--synth-prob", "0.06",
         "--eps-lo", "-3.7", "--ref", "dadda", "--threads", "2",
         "--synth-workers", "2", "--device", "cuda", "--mask", "sim",
         "--mask-slack", "0.8"]
ev = ["--pairs", P1, "--pairs15", P2, "--nbudget", "32", "--samples", "64",
      "--threads", "2", "--seed", "7", "--query-mult", "1.25", "--topk", "8"]


def q(c):
    return '"' + c.replace("\\", "/") + '"'


def chained(name, first, res, ddir, wait=None):
    flag = f"results/tcad/{name}.flag"
    pre = f"while [ ! -f {wait} ]; do sleep 60; done && " if wait else ""
    line = (pre + " ".join(q(c) for c in first) + " && "
            + " ".join(q(c) for c in ["python", "-u", EXH, "rows",
                                      f"{res}@{ddir}"])
            + f" && touch {flag}")
    return dict(name=name, cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", line])


jobs = []
for s in (0, 1, 2):
    run = f"runs/tcad/sim08c_s{s}"
    res = f"results/tcad/sim08c_s{s}_m125k8.json"
    jobs.append(chained(f"cont-s{s}", [
        "python", "-u", TE] + train +
        ["--seed", str(s), "--init-from", f"runs/tcad/sim08_s{s}",
         "--out", run, "--eval"] + ev +
        ["--prefs", "ADP", "--out", res, "--designs", f"{run}/designs_m125k8"],
        res, f"{run}/designs_m125k8"))
for s in (0, 1, 2):
    run = f"runs/tcad/sim08c_s{s}"
    res = f"results/tcad/sim08c_s{s}_m125k8_pdp.json"
    jobs.append(chained(f"cont-s{s}-pdp", [
        "python", "-u", EVW, "--run", run] + ev +
        ["--prefs", "PDP", "--out", res, "--designs",
         f"{run}/designs_m125k8_pdp"], res, f"{run}/designs_m125k8_pdp",
        wait=f"{run}/done.flag"))
json.dump(jobs, open(os.path.join(Q, "cont.json"), "w"), indent=1)
for j in jobs:
    print(j["name"])
