"""Jobs of the final configuration: simulated mask with slack 0.8 (selected
on the ablation runs, where slack 1.0 saturates the dual variable).

    python make_s08_jobs.py <scratchpad> <approxrl dir>

Writes queue/s08_main.json (three main runs), s08_abl.json (ablations,
independent policies, slack sweep, operand widths), s08_abl_post.json
(follow-up queries and the exhaustive pass of the ablations) and
s08_post.json (exhaustive, repair, power, half-training and K_s studies of
the main runs)."""
import json
import os
import sys

S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
Q = os.path.join(S, "tcad", "queue")
TE = os.path.join(T, "train_eval.py")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
SLACK = "0.8"
common = ["--sim-pairs", "65536", "--synth-prob", "0.06", "--eps-lo", "-3.7",
          "--ref", "dadda", "--threads", "2", "--synth-workers", "2",
          "--device", "cuda", "--mask", "sim"]


def job(name, res, cmd, **kw):
    return dict(name=name, cwd=R, done=os.path.join(R, res), cmd=cmd, **kw)


def flagged(name, cmd):
    flag = f"results/tcad/{name}.flag"
    line = " ".join(f'"{c}"' for c in cmd) + f" && touch {flag}"
    return job(name, flag, ["bash", "-c", line])


def dump(jobs, fname):
    json.dump(jobs, open(os.path.join(Q, fname), "w"), indent=1)
    print(f"{fname}: {len(jobs)} jobs")


# main runs ------------------------------------------------------------------
main = []
for s in (0, 1, 2):
    out, res = f"runs/tcad/sim08_s{s}", f"results/tcad/sim08_s{s}.json"
    main.append(job(f"sim08-s{s}", res, [
        "python", TE, "--episodes", "5120", "--ep-per-iter", "32", "--nenv",
        "16", "--max-synth", "400", "--ckpt-at", "2560"] + common +
        ["--mask-slack", SLACK, "--seed", str(s), "--out", out, "--eval",
         "--pairs", P1, "--pairs15", P2, "--nbudget", "32", "--samples", "64",
         "--prefs", "ADP,PDP", "--threads", "2", "--seed", "7", "--out", res]))
dump(main, "s08_main.json")

# ablations --------------------------------------------------------------------
base = ["--episodes", "900", "--ep-per-iter", "30", "--nenv", "15",
        "--max-synth", "120"] + common
ev = ["--pairs", P1, "--pairs15", P2, "--samples", "24", "--threads", "2",
      "--seed", "7"]
variants = {"ref": [], "no-cond": ["--no-cond"], "no-42": ["--no-42"],
            "no-drop": ["--no-drop"], "lam1": ["--fixed-lambda", "1.0"],
            "lam4": ["--fixed-lambda", "4.0"],
            "concat": ["--cond-mode", "concat"], "no-calib": ["--no-calib"]}


def abl_job(name, extra, slack=SLACK, seed=0, episodes="900", evx=None):
    out, res = f"runs/tcad/abl/{name}", f"results/tcad/abl/{name}.json"
    b = list(base)
    b[b.index("--episodes") + 1] = episodes
    return job(name, res, ["python", TE] + b + extra +
               ["--mask-slack", slack, "--seed", str(seed), "--out", out,
                "--eval"] + ev + (evx or ["--nbudget", "10", "--prefs", "ADP"])
               + ["--out", res])


abl = [abl_job(f"abl08-ref-s{s}", [], seed=s) for s in (0, 1, 2)]
for s in (0, 1, 2):
    for v, extra in variants.items():
        if v != "ref":
            abl.append(abl_job(f"abl08-{v}-s{s}", extra, seed=s))
# slack sweep: 1.0 and 1.25 exist (sabl-ref-s*, sabl-slack1.25-s0)
abl.append(abl_job("abl08-slack0.65-s0", [], slack="0.65"))
# independent fixed-budget policies
for eps in ("0.001", "0.005", "0.02", "0.1"):
    for tag, ep in (("full", "900"), ("equal", "225")):
        abl.append(abl_job(f"ind08-{tag}-e{eps}-s0",
                           ["--no-cond", "--fixed-eps", eps], episodes=ep,
                           evx=["--nbudget", "1", "--eps-lo", eps, "--eps-hi",
                                eps, "--prefs", "ADP"]))
# operand widths
for n in (8, 12):
    pp = os.path.join(S, "tcad", "pairs", f"pairs{n}_eval.bin")
    pm = os.path.join(S, "tcad", "pairs", f"pairs{n}m1_eval.bin")
    out, res = f"runs/tcad/gen{n}s08-s0", f"results/tcad/gen{n}s08-s0.json"
    abl.append(job(f"gen{n}s08-s0", res, [
        "python", TE, "--n", str(n), "--episodes", "2560", "--ep-per-iter",
        "32", "--nenv", "16", "--max-synth", "300"] + common +
        ["--mask-slack", SLACK, "--seed", "0", "--out", out, "--eval",
         "--pairs", pp, "--pairs15", pm, "--nbudget", "16", "--samples", "64",
         "--prefs", "ADP", "--threads", "2", "--seed", "7", "--out", res]))
dump(abl, "s08_abl.json")

# ablation follow-up -------------------------------------------------------------
post = []
EVW = os.path.join(T, "run_eval_win.py")
EXH = os.path.join(T, "run_exh_win.py")
for eps in ("0.001", "0.005", "0.02", "0.1"):
    name = f"ind08-cond-e{eps}-s0"
    res = f"results/tcad/abl/{name}.json"
    post.append(job(name, res, [
        "python", EVW, "--run", "runs/tcad/abl/abl08-ref-s0", "--pairs", P1,
        "--pairs15", P2, "--samples", "24", "--threads", "2", "--seed", "7",
        "--nbudget", "1", "--eps-lo", eps, "--eps-hi", eps, "--prefs", "ADP",
        "--out", res, "--designs", f"runs/tcad/abl/abl08-ref-s0/designs_e{eps}"]))
rows = [f"results/tcad/abl/{j['name']}.json@runs/tcad/abl/{j['name']}/designs"
        for j in abl if j["name"].startswith(("abl08-", "ind08-"))]
rows += [f"results/tcad/abl/ind08-cond-e{eps}-s0.json@runs/tcad/abl/"
         f"abl08-ref-s0/designs_e{eps}" for eps in ("0.001", "0.005", "0.02",
                                                     "0.1")]
post.append(flagged("s08_exh_abl", ["python", "-u", EXH, "rows"] + rows))
for n in (8, 12):
    post.append(flagged(f"s08_exh_width{n}", [
        "python", "-u", EXH, "rows",
        f"results/tcad/gen{n}s08-s0.json@runs/tcad/gen{n}s08-s0/designs",
        "--n", str(n)]))
dump(post, "s08_abl_post.json")

# main-run post-processing ---------------------------------------------------------
mp = []
for s in (0, 1, 2):
    run, res = f"runs/tcad/sim08_s{s}", f"results/tcad/sim08_s{s}.json"
    ver = f"results/tcad/sim08_s{s}_verified.json"
    mp.append(flagged(f"s08_exh_s{s}", ["python", "-u", EXH, "rows",
                                        f"{res}@{run}/designs"]))
    mp.append(job(f"s08-repair-s{s}", ver, [
        "python", "-u", os.path.join(T, "run_repair_win.py"), "--run", run,
        "--rows", res, "--pairs", P1, "--pairs15", P2, "--out", ver]))
for s in (0, 1, 2):
    run = f"runs/tcad/sim08_s{s}"
    mp.append(flagged(f"s08_glp_s{s}", [
        "python", "-u", os.path.join(T, "run_glp_win.py"), "rows",
        f"results/tcad/sim08_s{s}.json@{run}/designs",
        f"results/tcad/sim08_s{s}_verified.json@{run}/designs"]))
for s in (0, 1, 2):
    run = f"runs/tcad/sim08_s{s}"
    res = f"results/tcad/sim08_s{s}_ep2560.json"
    mp.append(job(f"s08-ep2560-s{s}", res, [
        "python", "-u", EVW, "--run", run, "--ckpt", "_ep2560", "--pairs", P1,
        "--pairs15", P2, "--nbudget", "16", "--samples", "64", "--prefs", "ADP",
        "--threads", "2", "--seed", "7", "--out", res, "--designs",
        f"{run}/designs_ep2560"]))
mp.append(flagged("s08_exh_ep2560", ["python", "-u", EXH, "rows"] + [
    f"results/tcad/sim08_s{s}_ep2560.json@runs/tcad/sim08_s{s}/designs_ep2560"
    for s in (0, 1, 2)]))
for k in (16, 64, 256):
    run = "runs/tcad/sim08_s0"
    res = f"results/tcad/sim08_s0_k{k}.json"
    mp.append(job(f"s08-ks{k}-s0", res, [
        "python", "-u", EVW, "--run", run, "--pairs", P1, "--pairs15", P2,
        "--nbudget", "8", "--samples", str(k), "--prefs", "ADP", "--threads",
        "2", "--seed", "7", "--out", res, "--designs", f"{run}/designs_k{k}"]))
mp.append(flagged("s08_exh_ks", ["python", "-u", EXH, "rows"] + [
    f"results/tcad/sim08_s0_k{k}.json@runs/tcad/sim08_s0/designs_k{k}"
    for k in (16, 64, 256)]))
mp.append(job("s08-apps", "runs/tcad/apps5.done", [
    "bash", "-c", f'python -u "{os.path.join(T, "apps_lists5.py")}" > '
    f'runs/tcad/apps5.log 2>&1 && touch runs/tcad/apps5.done']))
dump(mp, "s08_post.json")
