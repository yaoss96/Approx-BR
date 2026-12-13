"""Post-processing of the simulated-mask main runs."""
import json, os, sys
S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")


def flagged(name, cmd):
    flag = f"results/tcad/{name}.flag"
    line = " ".join(f'"{c}"' for c in cmd) + f" && touch {flag}"
    return dict(name=name, cwd=R, done=os.path.join(R, flag), cmd=["bash", "-c", line])


jobs = []
for s in (0, 1, 2):
    run, res = f"runs/tcad/sim_s{s}", f"results/tcad/sim_s{s}.json"
    jobs.append(flagged(f"sim_exh_s{s}", ["python", "-u", os.path.join(T, "run_exh_win.py"),
                                          "rows", f"{res}@{run}/designs"]))
    jobs.append(dict(name=f"sim-repair-s{s}", cwd=R,
                     done=os.path.join(R, f"results/tcad/sim_s{s}_verified.json"),
                     cmd=["python", "-u", os.path.join(T, "run_repair_win.py"), "--run", run,
                          "--rows", res, "--pairs", P1, "--pairs15", P2,
                          "--out", f"results/tcad/sim_s{s}_verified.json"]))
for s in (0, 1, 2):
    run = f"runs/tcad/sim_s{s}"
    res = f"results/tcad/sim_s{s}_ep2560.json"
    jobs.append(dict(name=f"sim-ep2560-s{s}", cwd=R, done=os.path.join(R, res),
                     cmd=["python", "-u", os.path.join(T, "run_eval_win.py"), "--run", run,
                          "--ckpt", "_ep2560", "--pairs", P1, "--pairs15", P2,
                          "--nbudget", "16", "--samples", "64", "--prefs", "ADP",
                          "--threads", "2", "--seed", "7", "--out", res,
                          "--designs", f"{run}/designs_ep2560"]))
jobs.append(flagged("sim_exh_ep2560", ["python", "-u", os.path.join(T, "run_exh_win.py"), "rows"]
                    + [f"results/tcad/sim_s{s}_ep2560.json@runs/tcad/sim_s{s}/designs_ep2560"
                       for s in (0, 1, 2)]))
glp = ["python", "-u", os.path.join(T, "run_glp_win.py"), "rows"]
for s in (0, 1, 2):
    jobs.append(flagged(f"sim_glp_s{s}", glp + [
        f"results/tcad/sim_s{s}.json@runs/tcad/sim_s{s}/designs",
        f"results/tcad/sim_s{s}_verified.json@runs/tcad/sim_s{s}/designs"]))
json.dump(jobs, open(os.path.join(S, "tcad", "queue", "sim_post.json"), "w"), indent=1)
print(len(jobs), "jobs")
