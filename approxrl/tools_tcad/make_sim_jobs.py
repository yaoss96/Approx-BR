"""Jobs of the simulated-mask version: main runs (train + evaluate) and the
ablations, in the format of queue_runner.py."""
import json, os, sys
S, R = sys.argv[1], sys.argv[2]
TE = os.path.join(S, "tcad", "tools", "train_eval.py")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
common = ["--sim-pairs", "65536", "--synth-prob", "0.06", "--eps-lo", "-3.7",
          "--ref", "dadda", "--threads", "2", "--synth-workers", "2",
          "--device", "cuda", "--mask", "sim"]
main = []
for s in (0, 1, 2):
    out, res = f"runs/tcad/sim_s{s}", f"results/tcad/sim_s{s}.json"
    main.append(dict(name=f"sim-s{s}", cwd=R, done=os.path.join(R, res), cmd=[
        "python", TE, "--episodes", "5120", "--ep-per-iter", "32", "--nenv", "16",
        "--max-synth", "400", "--ckpt-at", "2560"] + common +
        ["--seed", str(s), "--out", out, "--eval", "--pairs", P1, "--pairs15", P2,
         "--nbudget", "32", "--samples", "64", "--prefs", "ADP,PDP",
         "--threads", "2", "--seed", "7", "--out", res]))
json.dump(main, open(os.path.join(S, "tcad", "queue", "sim_main.json"), "w"), indent=1)

base = ["--episodes", "900", "--ep-per-iter", "30", "--nenv", "15",
        "--max-synth", "120"] + common
ev = ["--pairs", P1, "--pairs15", P2, "--samples", "24", "--threads", "2",
      "--seed", "7"]
variants = {"ref": [], "no-cond": ["--no-cond"], "no-42": ["--no-42"],
            "no-drop": ["--no-drop"], "lam1": ["--fixed-lambda", "1.0"],
            "lam4": ["--fixed-lambda", "4.0"], "concat": ["--cond-mode", "concat"],
            "no-calib": ["--no-calib"]}
abl = []
for seed in (0, 1, 2):
    for v, extra in variants.items():
        name = f"sabl-{v}-s{seed}"
        out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
        abl.append(dict(name=name, cwd=R, done=os.path.join(R, res),
                        cmd=["python", TE] + base + extra + ["--seed", str(seed),
                             "--out", out, "--eval"] + ev +
                            ["--nbudget", "10", "--prefs", "ADP", "--out", res]))
for sl in ("0.8", "1.25"):
    name = f"sabl-slack{sl}-s0"
    out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
    abl.append(dict(name=name, cwd=R, done=os.path.join(R, res),
                    env={"APRL_SIM_SLACK": sl},
                    cmd=["python", TE] + base + ["--seed", "0", "--out", out,
                         "--eval"] + ev + ["--nbudget", "10", "--prefs", "ADP",
                                           "--out", res]))
for eps in ("0.001", "0.005", "0.02", "0.1"):
    for tag, ep in (("full", "900"), ("equal", "225")):
        name = f"sindep-{tag}-e{eps}-s0"
        out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
        b = list(base)
        b[b.index("--episodes") + 1] = ep
        abl.append(dict(name=name, cwd=R, done=os.path.join(R, res),
                        cmd=["python", TE] + b + ["--no-cond", "--fixed-eps", eps,
                             "--seed", "0", "--out", out, "--eval"] + ev +
                            ["--nbudget", "1", "--eps-lo", eps, "--eps-hi", eps,
                             "--prefs", "ADP", "--out", res]))
json.dump(abl, open(os.path.join(S, "tcad", "queue", "sim_abl.json"), "w"), indent=1)
print(len(main), "main jobs,", len(abl), "ablation jobs")
