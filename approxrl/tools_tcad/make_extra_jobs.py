"""Follow-up experiments of the journal version.

1. The mask-slack sweep with three seeds: rho = 0.65 and 1.25 for seeds 1
   and 2 (seed 0 exists), in the ablation configuration.
2. The conditioning ablation for the power--delay preference: the full,
   unconditioned and concatenated variants (three seeds each) queried at the
   ten ablation budgets with the power--delay weights.
3. The exhaustive pass of all new designs and simulated power for the
   power--delay ones.

    python make_extra_jobs.py <scratchpad> <approxrl dir>  ->  queue/extra.json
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
GLP = os.path.join(T, "run_glp_win.py")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
common = ["--sim-pairs", "65536", "--synth-prob", "0.06", "--eps-lo", "-3.7",
          "--ref", "dadda", "--threads", "2", "--synth-workers", "2",
          "--device", "cuda", "--mask", "sim"]
base = ["--episodes", "900", "--ep-per-iter", "30", "--nenv", "15",
        "--max-synth", "120"] + common
ev = ["--pairs", P1, "--pairs15", P2, "--samples", "24", "--threads", "2",
      "--seed", "7"]


def job(name, res, cmd):
    return dict(name=name, cwd=R, done=os.path.join(R, res), cmd=cmd)


def flagged(name, cmd):
    flag = f"results/tcad/{name}.flag"
    line = " ".join(f'"{c}"' for c in cmd) + f" && touch {flag}"
    return job(name, flag, ["bash", "-c", line])


def abl_job(name, slack, seed):
    out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
    return job(name, res, ["python", TE] + base +
               ["--mask-slack", slack, "--seed", str(seed), "--out", out,
                "--eval"] + ev + ["--nbudget", "10", "--prefs", "ADP",
                                  "--out", res])


jobs = []
for s in (1, 2):
    jobs.append(abl_job(f"abl08-slack0.65-s{s}", "0.65", s))
    jobs.append(abl_job(f"sabl-slack1.25-s{s}", "1.25", s))
pdp_rows = []
for v in ("ref", "no-cond", "concat"):
    for s in (0, 1, 2):
        name = f"abl08-{v}-s{s}"
        res = f"results/tcad/abl/{name}_pdp.json"
        ddir = f"runs/tcad/abl/{name}/designs_pdp"
        jobs.append(job(f"{name}-pdp", res, [
            "python", EVW, "--run", f"runs/tcad/abl/{name}"] + ev +
            ["--nbudget", "10", "--prefs", "PDP", "--out", res,
             "--designs", ddir]))
        pdp_rows.append(f"{res}@{ddir}")
new_rows = [f"results/tcad/abl/{j['name']}.json@runs/tcad/abl/{j['name']}/designs"
            for j in jobs if j["name"].startswith(("abl08-slack", "sabl-slack"))]
# the post-processing runs from its own queue, after every job above is done
post = [flagged("extra_exh", ["python", "-u", EXH, "rows"] + new_rows
                + pdp_rows),
        flagged("extra_glp", ["python", "-u", GLP, "rows"] + pdp_rows)]
json.dump(jobs, open(os.path.join(Q, "extra.json"), "w"), indent=1)
json.dump(post, open(os.path.join(Q, "extra_post.json"), "w"), indent=1)
for j in jobs + post:
    print(j["name"])
