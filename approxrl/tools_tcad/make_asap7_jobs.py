"""Technology transfer to ASAP7 (RVT, TT; in_asap7.py), 16 bits, revised
protocol at 16 area--delay budgets, three seeds:

  ft-s<s>   the continued Nangate45 policy fine-tuned for 1280 episodes in
            ASAP7 (empty calibration, ASAP7 cell characterization),
  zs-s<s>   the same policy without fine-tuning (raw structural estimate),
  sc-s<s>   a policy trained from scratch for the same 1280 episodes,
  floor     the floor designs synthesized in ASAP7,
  rules     the rule family screened and selected in ASAP7 (calibration of
            ft-s0) and synthesized there,
  transfer  the per-budget Nangate45 winners of the rules and the policies
            synthesized in ASAP7.

Each query set is followed by its exhaustive pass (technology-independent).

    python make_asap7_jobs.py <scratchpad> <approxrl dir>  ->  queue/asap7.json
"""
import json
import os
import sys

S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
Q = os.path.join(S, "tcad", "queue")
IN = os.path.join(T, "in_asap7.py")
TE = os.path.join(T, "train_eval.py")
EXH = os.path.join(T, "run_exh_win.py")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
train = ["--ep-per-iter", "32", "--nenv", "16", "--max-synth", "400",
         "--sim-pairs", "65536", "--synth-prob", "0.06", "--eps-lo", "-3.7",
         "--ref", "dadda", "--threads", "2", "--synth-workers", "2",
         "--device", "cuda", "--mask", "sim", "--mask-slack", "0.8"]
ev = ["--pairs", P1, "--pairs15", P2, "--nbudget", "16", "--samples", "64",
      "--prefs", "ADP", "--threads", "2", "--seed", "7", "--query-mult",
      "1.25", "--topk", "8"]
RT, RS = "runs/tcad/asap7", "results/tcad/asap7"


def q(c):
    return '"' + c.replace("\\", "/") + '"'


def job(name, steps, wait=None):
    flag = f"{RS}/{name}.flag"
    pre = f"while [ ! -f {wait} ]; do sleep 60; done && " if wait else ""
    line = pre + " && ".join(" ".join(q(c) for c in st) for st in steps)
    return dict(name=f"a7-{name}", cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", line + f" && touch {flag}"])


def policy(kind, s):
    run, res = f"{RT}/{kind}-s{s}", f"{RS}/{kind}-s{s}_m125k8.json"
    ddir = f"{run}/designs_m125k8"
    if kind == "zs":
        tr = ["--episodes", "0", "--init-from", f"runs/tcad/sim08c_s{s}",
              "--reset-cal"]
    elif kind == "ft":
        tr = ["--episodes", "1280", "--init-from", f"runs/tcad/sim08c_s{s}",
              "--reset-cal"]
    else:
        tr = ["--episodes", "1280"]
    return job(f"{kind}-s{s}", [
        ["python", "-u", IN, TE] + tr + train +
        ["--seed", str(s), "--out", run, "--eval"] + ev +
        ["--out", res, "--designs", ddir],
        ["python", "-u", EXH, "rows", f"{res}@{ddir}"]])


jobs = [policy("ft", 0),
        job("floor", [["python", "-u", IN, os.path.join(T, "floor_asap7.py"),
                       f"{RS}/floor.json"]]),
        job("rules", [["python", "-u", IN, os.path.join(T, "run_rules_win.py"),
                       "--n", "16", "--cal-from", f"{RT}/ft-s0", "--pairs", P1,
                       "--pairs15", P2, "--out", f"{RS}/rules.json",
                       "--workers", "2"],
                      ["python", "-u", EXH, "rows",
                       f"{RS}/rules.json@{RS}/rules_designs"]],
            wait=f"{RS}/ft-s0.flag"),
        policy("zs", 0), policy("ft", 1), policy("ft", 2),
        policy("zs", 1), policy("zs", 2),
        policy("sc", 0), policy("sc", 1), policy("sc", 2),
        job("transfer", [["python", "-u", IN,
                          os.path.join(T, "transfer_asap7.py"),
                          f"{RS}/transfer.json"],
                         ["python", "-u", EXH, "rows",
                          f"{RS}/transfer.json@{RS}/transfer_designs"]])]
json.dump(jobs, open(os.path.join(Q, "asap7.json"), "w"), indent=1)
for j in jobs:
    print(j["name"])
