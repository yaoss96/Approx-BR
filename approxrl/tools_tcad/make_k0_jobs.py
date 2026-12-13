"""Jobs that credit every family built in our environment with the
uncompensated (K=0) variants of its designs: the floor and the rules at 8, 12
and 16 bits are regenerated with both variants (designs already synthesized
come from the synthesis cache), the compensated designs of GA, NSGA-II and the
policies get K=0 twins, and all new designs go through the exhaustive error,
simulated power and application passes.

    python make_k0_jobs.py <scratchpad> <approxrl dir>   ->  queue/k0.json
"""
import json
import os
import sys

S, R = sys.argv[1], sys.argv[2]
T = os.path.join(S, "tcad", "tools")
Q = os.path.join(S, "tcad", "queue")
PD = os.path.join(S, "tcad", "pairs")
POST_LOG = os.path.join(Q, "s08_post.log").replace("\\", "/")


def tool(name):
    return os.path.join(T, name).replace("\\", "/")


def flagged(name, line):
    flag = f"results/tcad/{name}.flag"
    return dict(name=name, cwd=R, done=os.path.join(R, flag),
                cmd=["bash", "-c", f"{line} && touch {flag}"])


def py(script, *args):
    return " ".join([f'python -u "{tool(script)}"'] + [f'"{a}"' for a in args])


jobs = []
for n in (8, 12):
    jobs.append(flagged(f"k0-floor{n}", py("run_floor_n_win.py", str(n),
                                           f"results/tcad/floor_n{n}.json")))
    jobs.append(flagged(f"k0-rules{n}", py(
        "run_rules_win.py", "--n", str(n), "--cal-from", f"runs/tcad/gen{n}-s0",
        "--pairs", os.path.join(PD, f"pairs{n}_eval.bin"),
        "--pairs15", os.path.join(PD, f"pairs{n}m1_eval.bin"),
        "--out", f"results/tcad/rules_n{n}.json", "--workers", "2")))
jobs.append(flagged("k0-floor16", py("run_p0_win.py")))
jobs.append(flagged("k0-rules16", py(
    "run_rules_win.py", "--cal-from", "runs/tcad/main_s0",
    "--pairs", os.path.join(PD, "pairs_eval.bin"),
    "--pairs15", os.path.join(PD, "pairs15_eval.bin"),
    "--out", "results/tcad/rules.json", "--workers", "2")))
src = ["ga:0=results/tcad/ga_s0.json"]
for s in (0, 1, 2):
    src += [f"nsga2:{s}=results/tcad/nsga2_s{s}.json",
            f"rl-kappa:{s}=results/tcad/rl_s{s}_verified.json"
            f"@runs/tcad/main_s{s}/designs",
            f"rl-slack1:{s}=results/tcad/sim_s{s}_verified.json"
            f"@runs/tcad/sim_s{s}/designs",
            f"rl:{s}=results/tcad/sim08_s{s}_verified.json"
            f"@runs/tcad/sim08_s{s}/designs"]
# the twins of the final policy need its repaired designs
wait_repair = (f'until grep -q "done\\] s08-repair-s2" "{POST_LOG}"; '
               f'do sleep 60; done')
jobs.append(flagged("k0-twins", wait_repair + " && " + py(
    "run_ktwins_win.py", "results/tcad/ktwins.json", *src, "--workers", "2")))
jobs.append(flagged("k0-exh", " && ".join([
    py("run_exh_win.py", "floor"),
    py("run_exh_win.py", "rows", "results/tcad/rules.json",
       "results/tcad/ktwins.json"),
    py("run_exh_win.py", "rows", "results/tcad/rules_n8.json", "--n", "8"),
    py("run_exh_win.py", "rows", "results/tcad/rules_n12.json", "--n", "12")])))
jobs.append(flagged("k0-glp", " && ".join([
    py("run_glp_win.py", "floor"),
    py("run_glp_win.py", "rows", "results/tcad/rules.json",
       "results/tcad/ktwins.json")])))
# run_apps_tcad.py rewrites its whole cache file: never next to another run
jobs.append(flagged("k0-apps", "until [ -f runs/tcad/apps5.done ]; do sleep 60; "
                    "done && " + py("apps_lists_k0.py")))
json.dump(jobs, open(os.path.join(Q, "k0.json"), "w"), indent=1)
print(len(jobs), "jobs")
for j in jobs:
    print(" ", j["name"], "::", j["cmd"][2][:160])
