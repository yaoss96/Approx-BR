"""Operand-width transfer, three seeds per width (8 and 12 bits), every
policy queried with the revised protocol (16 area-delay budgets, queries at
1.25 eps, eight candidates synthesized) and verified exhaustively:

  scratch    trained at the width from scratch for 2560 episodes (seed 0
             exists and is only re-queried),
  zero-shot  the 16-bit policy (10240 episodes) of the same seed, unchanged (0 episodes; the
             positional embeddings resampled to the new number of columns),
  fine-tune  the 16-bit policy trained 640 more episodes at the width.

    python make_width2_jobs.py <scratchpad> <approxrl dir>  ->  queue/width2.json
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
common = ["--ep-per-iter", "32", "--nenv", "16", "--max-synth", "300",
          "--sim-pairs", "65536", "--synth-prob", "0.06", "--eps-lo", "-3.7",
          "--ref", "dadda", "--threads", "2", "--synth-workers", "2",
          "--device", "cuda", "--mask", "sim", "--mask-slack", "0.8"]


def q(c):
    return '"' + c.replace("\\", "/") + '"'


def chained(name, first, res, ddir, n):
    flag = f"results/tcad/{name}.flag"
    line = (" ".join(q(c) for c in first) + " && "
            + " ".join(q(c) for c in ["python", "-u", EXH, "rows",
                                      f"{res}@{ddir}", "--n", str(n)])
            + f" && touch {flag}")
    return dict(name=name, cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", line])


jobs = []
for n in (12, 8):
    ev = ["--pairs", os.path.join(S, "tcad", "pairs", f"pairs{n}_eval.bin"),
          "--pairs15", os.path.join(S, "tcad", "pairs", f"pairs{n}m1_eval.bin"),
          "--nbudget", "16", "--samples", "64", "--prefs", "ADP",
          "--threads", "2", "--seed", "7", "--query-mult", "1.25",
          "--topk", "8"]
    for s in (0, 1, 2):
        for kind, extra in (("scratch", ["--episodes", "2560"]),
                            ("zs", ["--episodes", "0", "--init-from",
                                    f"runs/tcad/sim08c_s{s}"]),
                            ("ft", ["--episodes", "640", "--init-from",
                                    f"runs/tcad/sim08c_s{s}"])):
            run = (f"runs/tcad/gen{n}s08-s{s}" if kind == "scratch"
                   else f"runs/tcad/gen{n}{kind}-s{s}")
            res = f"results/tcad/{os.path.basename(run)}_m125k8.json"
            ddir = f"{run}/designs_m125k8"
            tail = ev + ["--out", res, "--designs", ddir]
            if kind == "scratch" and s == 0:
                first = ["python", "-u", EVW, "--run", run] + tail
            else:
                first = (["python", "-u", TE, "--n", str(n)] + extra + common
                         + ["--seed", str(s), "--out", run, "--eval"] + tail)
            jobs.append(chained(f"w{n}-{kind}-s{s}", first, res, ddir, n))
json.dump(jobs, open(os.path.join(Q, "width2.json"), "w"), indent=1)
for j in jobs:
    print(j["name"])
