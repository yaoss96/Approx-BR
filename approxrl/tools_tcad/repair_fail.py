"""Repair step of the revised protocol: for every query none of whose
synthesized candidates meets its budget on all operand pairs (or that
returned no candidate at all), run_repair.py samples the policy again at the
budget itself and verifies candidates exhaustively in increasing order of
estimated cost.  The repaired answers, with their synthesized cost in the
query's preference (as run_eval.py computes it), are written to
results/tcad/<run>_<tag><sfx>_repair.json next to the query results.

    python repair_fail.py <run_fmt> [tag]      e.g. sim08c_s{} m125k8
"""
import json
import os
import subprocess
import sys

T = os.path.dirname(os.path.abspath(__file__))
S = os.path.dirname(os.path.dirname(T))
R = r"D:/0906论文工程备份/Approx-RL/approxrl"
sys.path.insert(0, R)
os.chdir(R)
import tcad_data as TD  # noqa: E402

run_fmt = sys.argv[1]
tag = sys.argv[2] if len(sys.argv) > 2 else "m125k8"
P1 = os.path.join(S, "tcad", "pairs", "pairs_eval.bin")
P2 = os.path.join(S, "tcad", "pairs", "pairs15_eval.bin")
os.makedirs("results/tcad/repair_in", exist_ok=True)


def qk(r):
    return f"{r['eps']:.6e}"


for s in (0, 1, 2):
    run = run_fmt.format(s)
    for p in ("ADP", "PDP"):
        sfx = "" if p == "ADP" else "_pdp"
        res = f"results/tcad/{run}_{tag}{sfx}.json"
        ddir = f"runs/tcad/{run}/designs_{tag}{sfx}"
        out = f"results/tcad/{run}_{tag}{sfx}_repair.json"
        if not os.path.exists(res) or os.path.exists(out):
            continue
        rows = json.load(open(res))
        ds = TD.rows_designs(res, ddir, "rl", s)
        if any(not d.get("exhaustive") for d in ds):
            print(f"{res}: exhaustive pass incomplete, skipped", flush=True)
            continue
        ok = {qk(d) for d in ds if d["MRED"] <= d["eps"]}
        fail = [r for r in rows if qk(r) not in ok
                and (r.get("selected") or not r.get("netlist"))]
        print(f"{res}: {len(fail)} of {len({qk(r) for r in rows})} queries "
              f"without a candidate that meets the budget", flush=True)
        if not fail:
            continue
        fin = f"results/tcad/repair_in/{run}_{tag}{sfx}.json"
        with open(fin, "w") as f:
            json.dump(fail, f, indent=1)
        rc = subprocess.call([sys.executable, "-u",
                              os.path.join(T, "run_repair_win.py"),
                              "--run", f"runs/tcad/{run}", "--rows", fin,
                              "--designs", ddir, "--pairs", P1,
                              "--pairs15", P2, "--out", out + ".tmp"])
        if rc != 0:
            print(f"run_repair failed (rc={rc})", flush=True)
            continue
        from run_eval import load, cost_of, PREFS
        _, log, _ = load(f"runs/tcad/{run}")
        rep = json.load(open(out + ".tmp"))
        for r in rep:
            if r.get("repaired"):
                r["cost_real"] = cost_of(dict(area=r["area"], delay=r["delay"],
                                              power=r["power"]),
                                         PREFS[r["pref"]], log["ref"])[0]
                r["selected"], r["rank"] = True, None
        with open(out, "w") as f:
            json.dump(rep, f, indent=1)
        os.remove(out + ".tmp")
        print(f"  repaired {sum(1 for r in rep if r.get('repaired'))} of "
              f"{len(rep)} -> {out}", flush=True)
