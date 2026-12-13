"""Jobs that need the outputs of the main queue: exhaustive metrics of every
new design set, conditioned-policy queries for the independent-PPO table, and
gate-level power of the search baselines."""
import json, os, sys
S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
EXH = ["python", "-u", os.path.join(T, "run_exh_win.py"), "rows"]
GLP = ["python", "-u", os.path.join(T, "run_glp_win.py"), "rows"]


def flagged(name, cmd):
    flag = f"results/tcad/{name}.flag"
    line = " ".join(f'"{c}"' for c in cmd) + f" && touch {flag}"
    return dict(name=name, cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", line])


jobs = []
for eps in ("0.001", "0.005", "0.02", "0.1"):
    name = f"indep-cond-e{eps}-s0"
    res = f"results/tcad/abl/{name}.json"
    jobs.append(dict(name=name, cwd=R, done=os.path.join(R, res), cmd=[
        "python", os.path.join(T, "run_eval_win.py"), "--run",
        "runs/tcad/abl/abl-ref-s0", "--pairs", P1, "--pairs15", P2,
        "--samples", "24", "--threads", "2", "--seed", "7", "--nbudget", "1",
        "--eps-lo", eps, "--eps-hi", eps, "--prefs", "ADP", "--out", res,
        "--designs", f"runs/tcad/abl/abl-ref-s0/designs_e{eps}"]))
search = [f"results/tcad/nsga2_s{s}.json" for s in (0, 1, 2)] + ["results/tcad/ga_s0.json"]
jobs.append(flagged("exh_search", EXH + search))
jobs.append(flagged("exh_ep2560", EXH + [
    f"results/tcad/rl_s{s}_ep2560.json@runs/tcad/main_s{s}/designs_ep2560"
    for s in (0, 1, 2)]))
abl = [f"abl-{v}-s{s}" for s in (0, 1, 2) for v in (
    "ref", "no-cond", "no-42", "no-mask", "no-drop", "lam1", "lam4", "concat",
    "no-calib")]
abl += [f"abl-sigma{x}-s0" for x in ("1.0", "2.0", "3.0")]
abl += [f"indep-{t}-e{e}-s0" for e in ("0.001", "0.005", "0.02", "0.1")
        for t in ("full", "equal")]
args = [f"results/tcad/abl/{n}.json@runs/tcad/abl/{n}/designs" for n in abl]
args += [f"results/tcad/abl/indep-cond-e{e}-s0.json@runs/tcad/abl/abl-ref-s0/designs_e{e}"
         for e in ("0.001", "0.005", "0.02", "0.1")]
jobs.append(flagged("exh_abl", EXH + args))
for n in (8, 12):
    jobs.append(flagged(f"exh_gen{n}", EXH + [
        f"results/tcad/gen{n}-s0.json@runs/tcad/gen{n}-s0/designs", "--n", str(n)]))
jobs.append(flagged("glp_search", GLP + search))
json.dump(jobs, open(os.path.join(S, "tcad", "queue", "post2_jobs.json"), "w"), indent=1)
print(len(jobs), "jobs")
