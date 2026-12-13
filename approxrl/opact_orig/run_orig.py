"""Run the authors' OPACT (bin/opact.exe, built by build.sh) for a list of
configurations, each in its own directory with its own copy of the authors'
MyHDL generator (github.com/FCHXWH/ApproxMULT_MyHDL), and collect the
generated Verilog.

    OPACT_SRC=<dir with ApproxMULT_MyHDL/>  GRB_LICENSE_FILE=<gurobi.lic>
    python run_orig.py <out_dir> <MULT_SIZE> <stages,...> <Opt_Mode> \
        <bound,...> <Time_Bound_s> [--threads N] [--parallel P] [--timeout S]

The generator needs MyHDL on the PATH's python (OPACT_PYTHON_DIR is put
first on the PATH).  Writes <out_dir>/runs.json and <out_dir>/<run>/record.json:
one record per configuration with the solver's own report (cell counts,
analytical errors), wall-clock time and the path of Multiplier_KoggeStone.v
if one was generated.  The comparison of the paper used
    run_orig.py sweep16 16 4,5,6 0 1000,3162,...,31622777 600
    run_orig.py sweep16b 16 4,5,6 0 100,316,1778,...,17782794 600
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(HERE, "bin", "opact.exe")
GEN = os.path.join(os.environ.get("OPACT_SRC", ""), "ApproxMULT_MyHDL",
                   "ApproxMULT_MyHDL")
MODE_DIR = {0: "CEOA", 1: "CAOE", 2: "CoOpt"}


def outputs(d, m, mode, rec):
    """Fill in the generated Verilog, the solver's report and the bound the
    program used (its float conversion of argv) from the run directory."""
    subs = glob.glob(os.path.join(d, MODE_DIR[mode], str(m), "*"))
    v = os.path.join(subs[0], "Multiplier_KoggeStone.v") if len(subs) == 1 else ""
    rec["verilog"] = v if os.path.exists(v) else None
    if len(subs) == 1:
        rec["bound_used"] = float(os.path.basename(subs[0]))
        for f in glob.glob(os.path.join(subs[0], "*opt_error_*.txt")):
            rec["report"] = open(f).read()
    return rec


def run_one(out, m, s, mode, bound, tlim, threads, timeout=None):
    tag = f"m{m}_s{s}_mode{mode}_b{bound:g}"
    d = os.path.abspath(os.path.join(out, tag))
    if os.path.exists(os.path.join(d, "record.json")):
        rec = outputs(d, m, mode, json.load(open(os.path.join(d, "record.json"))))
        json.dump(rec, open(os.path.join(d, "record.json"), "w"), indent=1)
        return rec
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, "gen"))
    for f in glob.glob(os.path.join(GEN, "*.py")):
        shutil.copy(f, os.path.join(d, "gen"))
    # The released C++ writes the columns of a stage MSB-first (its internal
    # order), while the released generator reads them LSB-first; the
    # generator's own switch for this, "#Stage.reverse();" in ParseJson, is
    # enabled (the example JSON shipped with the generator is LSB-first).
    ip = os.path.join(d, "gen", "Interface.py")
    src = open(ip).read()
    assert src.count("#Stage.reverse();") == 1
    open(ip, "w").write(src.replace("#Stage.reverse();", "Stage.reverse();"))
    with open(os.path.join(d, "gurobi.env"), "w") as f:
        f.write(f"Threads {threads}\n")
    env = dict(os.environ)
    if os.environ.get("OPACT_PYTHON_DIR"):
        env["PATH"] = os.environ["OPACT_PYTHON_DIR"] + os.pathsep + env.get("PATH", "")
    t0 = time.time()
    # the allocation ILP has no time limit in the released code, so a run
    # is stopped only by this guard (recorded as returncode "timeout")
    with open(os.path.join(d, "stdout.txt"), "w") as fo:
        try:
            rc = subprocess.run([EXE, str(m), str(s), str(mode), f"{bound:.10g}",
                                 str(tlim), os.path.join(d, "gen") + os.sep],
                                cwd=d, env=env, stdout=fo,
                                stderr=subprocess.STDOUT,
                                timeout=timeout or 4 * tlim + 600).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    dt = time.time() - t0
    rec = dict(tag=tag, MULT_SIZE=m, stages=s, mode=mode, bound=bound,
               time_limit=tlim, returncode=rc, seconds=dt,
               allocation_solved=os.path.exists(os.path.join(d, "gurobi.sol")),
               order_solved=os.path.exists(os.path.join(d, "gurobi_CO.sol")))
    rec = outputs(d, m, mode, rec)
    json.dump(rec, open(os.path.join(d, "record.json"), "w"), indent=1)
    print(f"{tag}: {dt:.0f}s rc={rc} verilog={'yes' if rec['verilog'] else 'no'}",
          flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("m", type=int)
    ap.add_argument("stages")
    ap.add_argument("mode", type=int)
    ap.add_argument("bounds")
    ap.add_argument("tlim", type=int)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--parallel", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=None,
                    help="seconds per run (default 4 * Time_Bound_s + 600)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    jobs = [(s, float(b)) for s in map(int, a.stages.split(","))
            for b in a.bounds.split(",")]
    with ThreadPoolExecutor(max_workers=a.parallel) as pool:
        recs = list(pool.map(lambda j: run_one(a.out, a.m, j[0], a.mode, j[1],
                                               a.tlim, a.threads, a.timeout),
                             jobs))
    json.dump(recs, open(os.path.join(a.out, "runs.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
