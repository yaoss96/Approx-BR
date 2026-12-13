"""Second round of follow-up experiments (inference protocol and full-length
ablations), one queue, each job followed by its exhaustive pass.

1. The three policies queried with the revised protocol: each query at
   eps / rho = 1.25 eps (so the simulated mask tests exactly eps), the eight
   cheapest distinct feasible rollouts synthesized, area-delay (seeds 1, 2;
   seed 0 exists) and power-delay (seeds 0-2) preferences.
2. The conditioning and multiplier ablations at the full training length
   (5120 episodes, three seeds): unconditioned policy, query concatenated
   without FiLM, fixed lambda = 1; area-delay queries with the four cheapest
   candidates synthesized (the full method's numbers are its rank < 4
   candidates), then power-delay queries for the two conditioning variants.

    python make_tcad2_jobs.py <scratchpad> <approxrl dir>  ->  queue/tcad2.json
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
      "--threads", "2", "--seed", "7", "--query-mult", "1.25"]
VARIANTS = {"no-cond": ["--no-cond"], "concat": ["--cond-mode", "concat"],
            "lam1": ["--fixed-lambda", "1.0"]}


def q(c):
    return '"' + c.replace("\\", "/") + '"'


def chained(name, first, res, ddir, wait=None):
    """first, then the exhaustive pass of its rows, then a flag file."""
    flag = f"results/tcad/{name}.flag"
    pre = f"while [ ! -f {wait} ]; do sleep 60; done && " if wait else ""
    line = (pre + " ".join(q(c) for c in first) + " && "
            + " ".join(q(c) for c in ["python", "-u", EXH, "rows",
                                      f"{res}@{ddir}"])
            + f" && touch {flag}")
    return dict(name=name, cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", line])


jobs = []
for pref, seeds in (("ADP", (1, 2)), ("PDP", (0, 1, 2))):
    for s in seeds:
        sfx = "" if pref == "ADP" else "_pdp"
        res = f"results/tcad/sim08_s{s}_m125k8{sfx}.json"
        ddir = f"runs/tcad/sim08_s{s}/designs_m125k8{sfx}"
        jobs.append(chained(f"ev2-s{s}-{pref.lower()}", [
            "python", "-u", EVW, "--run", f"runs/tcad/sim08_s{s}"] + ev +
            ["--prefs", pref, "--topk", "8", "--out", res, "--designs", ddir],
            res, ddir))
for s in (0, 1, 2):
    for v, extra in VARIANTS.items():
        run = f"runs/tcad/abl5k/{v}-s{s}"
        res = f"results/tcad/abl5k/{v}-s{s}.json"
        jobs.append(chained(f"abl5k-{v}-s{s}", [
            "python", "-u", TE] + train + extra +
            ["--seed", str(s), "--out", run, "--eval"] + ev +
            ["--prefs", "ADP", "--topk", "4", "--out", res, "--designs",
             f"{run}/designs"], res, f"{run}/designs"))
for s in (0, 1, 2):
    for v in ("no-cond", "concat"):
        run = f"runs/tcad/abl5k/{v}-s{s}"
        res = f"results/tcad/abl5k/{v}-s{s}_pdp.json"
        jobs.append(chained(f"abl5k-{v}-s{s}-pdp", [
            "python", "-u", EVW, "--run", run] + ev +
            ["--prefs", "PDP", "--topk", "4", "--out", res, "--designs",
             f"{run}/designs_pdp"], res, f"{run}/designs_pdp",
            wait=f"{run}/done.flag"))
os.makedirs(os.path.join(R, "results", "tcad", "abl5k"), exist_ok=True)
json.dump(jobs, open(os.path.join(Q, "tcad2.json"), "w"), indent=1)
for j in jobs:
    print(j["name"])
