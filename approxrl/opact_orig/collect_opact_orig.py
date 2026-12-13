"""Designs of the authors' OPACT code (run_orig.py sweeps): each
generated Multiplier_KoggeStone module (their partial products, compressor
tree and Kogge-Stone adder) is wrapped as mult(A, B, P) and synthesized in our
flow, as generated ("ks") and with the final adder of the other families
("add", opact_adder.py), and written to results/tcad/opact_orig.json
(+ opact_orig_designs/), the layout of the other search families, for the
exhaustive pass and power.

    python collect_opact_orig.py <sweep_dir> [<sweep_dir> ...]

Rerunning it keeps the rows (and measured synthesis times) of designs whose
netlist is unchanged: the synthesis cache would otherwise report no time.
"""
import glob
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import winbridge  # noqa: F401  (runs synthesis through WSL on Windows)
except ImportError:
    pass
import opact_adder  # noqa: E402

R = os.path.dirname(HERE)
sys.path.insert(0, R)
os.chdir(R)
import synth  # noqa: E402

N = 16
W = """
module mult(A, B, P);
  input [{n1}:0] A;
  input [{n1}:0] B;
  output [{p1}:0] P;
  Multiplier_KoggeStone u(.A(A), .B(B), .OUTS(P));
endmodule
""".format(n1=N - 1, p1=2 * N - 1)
OUT = os.path.join("results", "tcad", "opact_orig.json")
DDIR = os.path.splitext(OUT)[0] + "_designs"
os.makedirs(DDIR, exist_ok=True)
old = {}
if os.path.exists(OUT):
    old = {r["netlist"]: r for r in json.load(open(OUT))["rows"]}
recs = [json.load(open(p)) for d in sys.argv[1:]
        for p in sorted(glob.glob(os.path.join(d, "*", "record.json")))]
jobs = []
for r in recs:
    v = r.get("verilog")
    if not v or not os.path.exists(v) or os.path.getsize(v) == 0:
        continue
    gen = open(v).read()
    for adder, src in (("ks", gen + W), ("add", opact_adder.with_adder(gen) + W)):
        tag = "opact_" + r["tag"] + ("_add" if adder == "add" else "")
        path = os.path.join(DDIR, tag + ".v")
        same = os.path.exists(path) and open(path).read() == src
        if not same:
            with open(path, "w") as f:
                f.write(src)
        prev = old.get(tag + ".v") if same else None
        jobs.append((tag, src, r, adder, prev))


def run(job):
    tag, src, r, adder, prev = job
    if prev and "synth_seconds" in prev:
        s = dict(area=prev["area"], delay=prev["delay"], p_total=prev["power"],
                 adp=prev["adp"], pdp=prev["pdp"])
        ts = prev["synth_seconds"]
    else:
        t0 = time.time()
        s = synth.synth(src, top="mult", tag=tag)
        ts = time.time() - t0
    print(f"  {tag:38s} ADP={s['adp']:8.1f}", flush=True)
    # eps: the design's MED bound as NMED (a key for the exhaustive pass; the
    # comparison uses the exhaustive MRED only); the bound is the one the
    # program used (its float conversion of the argument)
    b = r.get("bound_used", r["bound"])
    return dict(pref="opact" if adder == "ks" else "opact-add",
                eps=b / float((2 ** N - 1) ** 2), adder=adder,
                stages=r["stages"], mode=r["mode"], med_bound=b,
                K=0, report=r.get("report"), seconds=r["seconds"],
                synth_seconds=ts,
                time_limit=r["time_limit"], area=s["area"],
                delay=s["delay"], power=s["p_total"], adp=s["adp"],
                pdp=s["pdp"], netlist=tag + ".v")


with ThreadPoolExecutor(max_workers=2) as pool:
    rows = list(pool.map(run, jobs))
meta = dict(n_runs=len(recs), n_designs=sum(1 for r in rows if r["adder"] == "ks"),
            n_bounds=len({r["bound"] for r in recs}),
            bound_min=min(r["bound"] for r in recs),
            bound_max=max(r["bound"] for r in recs),
            stages=sorted({r["stages"] for r in recs}),
            time_limit=max(r["time_limit"] for r in recs),
            n_timeout=sum(1 for r in recs if r["returncode"] == "timeout"),
            timeout_seconds=max([r["seconds"] for r in recs
                                 if r["returncode"] == "timeout"] or [0]),
            seconds=sum(r["seconds"] for r in recs),
            source="github.com/FCHXWH/ApproximateMult (OPACT, DATE'22), "
                   "github.com/FCHXWH/ApproxMULT_MyHDL; Gurobi 10.0.1")
json.dump(dict(meta=meta, rows=rows), open(OUT, "w"), indent=1)
print(f"{meta['n_designs']} designs ({len(rows)} netlists) from {len(recs)} runs")
