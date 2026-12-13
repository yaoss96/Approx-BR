"""Write the ablation job list for queue_runner.py."""
import json, os, sys
S, R = sys.argv[1], sys.argv[2]
TE = os.path.join(S, "tcad", "tools", "train_eval.py")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
base = ["--episodes", "900", "--ep-per-iter", "30", "--nenv", "15",
        "--sim-pairs", "65536", "--synth-prob", "0.06", "--max-synth", "120",
        "--eps-lo", "-3.7", "--ref", "dadda", "--threads", "2",
        "--synth-workers", "2", "--device", "cuda"]
ev = ["--pairs", P1, "--pairs15", P2, "--samples", "24", "--threads", "2",
      "--seed", "7"]
variants = {"ref": [], "no-cond": ["--no-cond"], "no-42": ["--no-42"],
            "no-mask": ["--no-mask"], "no-drop": ["--no-drop"],
            "lam1": ["--fixed-lambda", "1.0"], "lam4": ["--fixed-lambda", "4.0"],
            "concat": ["--cond-mode", "concat"], "no-calib": ["--no-calib"]}
jobs = []
for seed in (0, 1, 2):
    for v, extra in variants.items():
        name = f"abl-{v}-s{seed}"
        out = f"runs/tcad/abl/{name}"
        res = f"results/tcad/abl/{name}.json"
        jobs.append(dict(name=name, cwd=R, done=os.path.join(R, res),
                         cmd=["python", TE] + base + extra +
                         ["--seed", str(seed), "--out", out, "--eval"] + ev +
                         ["--nbudget", "10", "--prefs", "ADP", "--out", res]))
for sig in ("1.0", "2.0", "3.0"):
    name = f"abl-sigma{sig}-s0"
    out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
    jobs.append(dict(name=name, cwd=R, done=os.path.join(R, res),
                     env={"APRL_MASK_SLACK": sig},
                     cmd=["python", TE] + base + ["--seed", "0", "--out", out,
                          "--eval"] + ev + ["--nbudget", "10", "--prefs", "ADP",
                                            "--out", res]))
# independent PPO per budget: full cost each, and equal total cost
for eps in ("0.001", "0.005", "0.02", "0.1"):
    for tag, ep in (("full", "900"), ("equal", "225")):
        name = f"indep-{tag}-e{eps}-s0"
        out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
        b = list(base)
        b[b.index("--episodes") + 1] = ep
        jobs.append(dict(name=name, cwd=R, done=os.path.join(R, res),
                         cmd=["python", TE] + b + ["--no-cond", "--fixed-eps", eps,
                              "--seed", "0", "--out", out, "--eval"] + ev +
                             ["--nbudget", "1", "--eps-lo", eps, "--eps-hi", eps,
                              "--prefs", "ADP", "--out", res]))
os.makedirs(os.path.join(R, "results", "tcad", "abl"), exist_ok=True)
os.makedirs(os.path.join(R, "runs", "tcad", "abl"), exist_ok=True)
json.dump(jobs, open(os.path.join(S, "tcad", "queue", "abl_jobs.json"), "w"), indent=1)
print(len(jobs), "jobs")
