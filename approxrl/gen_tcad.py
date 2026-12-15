"""Emit the data of the journal version (paper/tcad/data/).

Every comparison uses exhaustive error metrics (all operand pairs, see
run_exhaustive.py) and, for energy, power from gate-level simulation (see
run_glpower.py).  Inputs that are not available yet are skipped, so the script
can be re-run as experiments finish.  The conference files in paper/data are
left untouched.
"""

from __future__ import annotations

import glob
import json
import os
import re

import numpy as np

import tcad_data as TD
import tcad_metrics as TM

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "paper", "tcad", "data")
os.makedirs(OUT, exist_ok=True)
SEEDS = (0, 1, 2)
GRID = TM.EPS_GRID
# the runs whose policies the paper reports (5120 episodes)
MAIN_RUN = "sim08c_s{}"            # the continued runs, 10240 episodes


def _nsga_runs():
    """NSGA-II result names (unseeded, seeded by the rules): the runs with as
    many evaluations as the continued policies' training episodes (10240)
    once all three seeds are complete, else the 5120-evaluation runs."""
    def done(name):
        return all(os.path.exists(os.path.join(TD.TC, f"{name}_s{s}.flag"))
                   for s in SEEDS)
    return ("nsga2u10k" if done("nsga2u10k") else "nsga2",
            "nsga2r10k" if done("nsga2r10k") else "nsga2r")


NSGA_U, NSGA_R = _nsga_runs()
REPS = [5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 1e-1]

M = []


def mac(name, value):
    assert name.isalpha(), name
    M.append(f"\\newcommand{{\\{name}}}{{{value}}}")


def mac_re(name, value):
    """Redefine a macro of the conference data (paper/data/numbers.tex)."""
    assert name.isalpha(), name
    M.append(f"\\renewcommand{{\\{name}}}{{{value}}}")


def f(x, n=1):
    try:
        return "n/a" if x is None or not np.isfinite(x) else f"{x:.{n}f}"
    except TypeError:
        return "n/a"


def pval(a, b):
    """Two-sided Wilcoxon signed-rank test of the log cost ratio over the
    budgets (paired), formatted for the text."""
    from scipy.stats import wilcoxon
    d = np.log(np.asarray(a) / np.asarray(b))
    d = d[np.isfinite(d)]
    if np.count_nonzero(d) < 6:
        return "---"
    p = float(wilcoxon(d).pvalue)
    return "$<0.001$" if p < 1e-3 else f"${p:.2g}$" if p < 0.1 else f"${p:.2f}$"


def ptext(s):
    """A table entry of pval() as a relation for the text, which writes
    $p\\Macro$: '<0.001' or '=0.019'."""
    if s == "---":
        return "=\\mathrm{n/a}"
    s = s.strip("$")
    return s if s.startswith("<") else "=" + s


def write_dat(name, rows, header):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(" ".join(header) + "\n")
        for r in rows:
            fh.write(" ".join("nan" if v is None or (isinstance(v, float) and
                                                     not np.isfinite(v))
                              else f"{v:.6g}" for v in r) + "\n")


def write_tex(name, body):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write(body)


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------

def load_all():
    D = dict(exact=TD.exact_designs(), floor=TD.floor_designs(),
             lib=TD.library_designs(), rules=TD.search_designs("rules", "rules"),
             ga=TD.search_designs("ga_s0", "ga", 0),
             evo=TD.rows_designs(os.path.join(TD.TC, "evoapprox.json"),
                                 os.path.join(HERE, "runs", "tcad",
                                              "evoapprox_designs"),
                                 "evoapprox"))
    # the policies queried with the revised protocol (every synthesized
    # candidate), and with the protocol of the conference version (one design
    # per query at eps, verified and repaired)
    D["rl"] = {s: TD.topk_designs(seeds=(s,), run_fmt=MAIN_RUN) for s in SEEDS}
    D["rl1"] = {s: TD.rl_designs(seeds=(s,)) for s in SEEDS}
    D["rl_ans"] = {s: answers(D["rl"][s]) for s in SEEDS}
    D["rl_raw"] = {s: TD.rl_designs(seeds=(s,), verified=False) for s in SEEDS}
    # the same configuration with the mask at slack 1.0
    D["rl10"] = {s: TD.rl_designs(seeds=(s,), mask="sim10") for s in SEEDS}
    # the same model trained with the kappa-proxy mask of the conference version
    D["rlk"] = {s: TD.rl_designs(seeds=(s,), mask="kappa") for s in SEEDS}
    D["rlk_raw"] = {s: TD.rl_designs(seeds=(s,), verified=False, mask="kappa")
                    for s in SEEDS}
    D["nsga"] = {s: TD.search_designs(f"{NSGA_U}_s{s}", NSGA_U, s)
                 for s in SEEDS}
    # the same search with its initial population seeded by rule trees
    D["nsgar"] = {s: TD.search_designs(f"{NSGA_R}_s{s}", NSGA_R, s)
                  for s in SEEDS}
    # OPACT run with the authors' code (github.com/FCHXWH/ApproximateMult
    # and ApproxMULT_MyHDL, Gurobi), its designs synthesized in our flow
    D["opact"] = TD.search_designs("opact_orig", "opact")
    # our extension of its allocation ILP (run_opact.py: our cells, truncation
    # and a compensation constant, HiGHS), compared head to head only
    D["opact_t"] = TD.search_designs("opact", "opact_t")
    D["twins"] = TD.twin_designs()
    return D


def families(D, protocol="P1"):
    """name -> designs usable in the protocol (exhaustive metrics present).
    Every family built in our environment includes the K=0 variants of its
    compensated designs (the floor and the rules generate them directly)."""
    key = "MRED" if protocol == "P1" else "MRED15"
    lib = [d for d in D["lib"] if d.get("ok" if protocol == "P1" else "ok15")]
    tw = D.get("twins", {})
    fam = {"library": lib, "evoapprox": D["evo"], "floor": D["floor"],
           "rules": D["rules"], "ga": D["ga"] + tw.get(("ga", 0), []),
           "opact": D["opact"]}
    for s in SEEDS:
        fam[f"nsga2-s{s}"] = D["nsga"][s] + tw.get((NSGA_U, s), [])
        fam[f"nsga2r-s{s}"] = D["nsgar"][s] + tw.get((NSGA_R, s), [])
        # the candidates of the revised protocol have no K=0 twins (main()
        # reports how many of them are compensated at all)
        fam[f"rl-s{s}"] = D["rl"][s]
        fam[f"rl1-s{s}"] = D["rl1"][s] + tw.get(("rl", s), [])
        fam[f"rlk-s{s}"] = D["rlk"][s] + tw.get(("rl-kappa", s), [])
        fam[f"rlt-s{s}"] = D["rl10"][s] + tw.get(("rl-slack1", s), [])
    return {k: [d for d in v if d.get("exhaustive") and key in d]
            for k, v in fam.items()}, key


def answers(ds):
    """The answer of each query of the revised protocol: the cheapest
    synthesized candidate (in the query's preference) that meets the budget
    on all operand pairs, else the repaired design (repair_fail.py), else the
    one run_eval.py selected.  Each answer carries the number of candidates
    and of feasible ones (repaired designs are not candidates)."""
    by_q = {}
    for d in ds:
        by_q.setdefault((d["pref"], _qkey(d)), []).append(d)
    out = []
    for group in by_q.values():
        cands = [d for d in group if not d.get("repaired")]
        ok = [d for d in cands if d.get("exhaustive") and d["MRED"] <= d["eps"]]
        rep = [d for d in group if d.get("repaired") and d.get("exhaustive")
               and d["MRED"] <= d["eps"]]
        pick = (min(ok, key=lambda d: d["row"]["cost_real"]) if ok else
                rep[0] if rep else
                next((d for d in cands if d["row"].get("selected")),
                     cands[0] if cands else group[0]))
        out.append(dict(pick, n_cand=len(cands), n_ok=len(ok)))
    return out


# ---------------------------------------------------------------------------
# comparisons
# ---------------------------------------------------------------------------

def compare(D, protocol, cost, cname, y_ref):
    fam, key = families(D, protocol)
    fam = {k: v for k, v in fam.items() if v}
    if not fam:
        return None
    curves = {k: TM.curve(v, cost, GRID, key) for k, v in fam.items()}
    reg, oracle = TM.regret(curves)
    tag = protocol.replace("P1", "POne").replace("P2", "PTwo") + cname
    # the policy's regret with OPACT left out of the comparison (the
    # reference the conference version and the first revision used)
    rn, _ = TM.regret({k: v for k, v in curves.items()
                       if not k.startswith("opact")})
    rr = [np.nanmedian(np.where(np.isfinite(rn[k]), rn[k], np.nan))
          for k in rn if k.startswith("rl-")]
    if rr:
        mac(f"RegRlNoOpact{tag}", f(100 * float(np.median(rr)), 1))
    rl = [k for k in fam if k.startswith("rl-")]
    rl1 = [k for k in fam if k.startswith("rl1-")]
    rlk = [k for k in fam if k.startswith("rlk-")]
    rlt = [k for k in fam if k.startswith("rlt-")]
    nsga = [k for k in fam if k.startswith("nsga2-")]
    nsgar = [k for k in fam if k.startswith("nsga2r-")]
    # budgets on which a seed's policy beats every baseline family (the
    # top-1, kappa-mask and slack-1.0 variants of the policy are not
    # baselines)
    wins = []
    for k in rl:
        rest = [curves[o] for o in fam
                if not o.startswith(("rl-", "rl1-", "rlk-", "rlt-"))]
        best_other = np.min(np.vstack(rest), axis=0) if rest else np.inf
        wins.append(int(np.sum(curves[k] < best_other)))
    if wins:
        mac(f"Win{tag}", f"{int(np.median(wins))}")
        mac(f"WinLo{tag}", f"{min(wins)}")
        mac(f"WinHi{tag}", f"{max(wins)}")

    # head to head: the policy (median over seeds) against each family
    def med_curve(keys):
        return np.median(np.vstack([curves[k] for k in keys]), axis=0)
    if rl:
        c_main = med_curve(rl)
        # the mask variants were queried with the conference protocol, so
        # they are compared with the policy queried the same way
        c_top1 = med_curve(rl1) if rl1 else None
        for name, keys in (("Rules", ["rules"]), ("Floor", ["floor"]),
                           ("Nsga", nsga), ("NsgaRules", nsgar),
                           ("Opact", ["opact"]),
                           ("Evo", ["evoapprox"]),
                           ("Lib", ["library"]), ("Ga", ["ga"]),
                           ("RlTopOne", rl1),
                           ("RlKappa", rlk), ("RlSlackOne", rlt)):
            keys = [k for k in keys if k in curves]
            if not keys:
                continue
            c_rl = (c_top1 if name in ("RlKappa", "RlSlackOne")
                    and c_top1 is not None else c_main)
            c = med_curve(keys)
            ok = np.isfinite(c_rl) & np.isfinite(c)
            mac(f"Vs{name}Win{tag}", int(np.sum(c_rl[ok] < c[ok])))
            mac(f"Vs{name}Lose{tag}", int(np.sum(c_rl[ok] > c[ok])))
            if ok.any():
                gain = float(np.mean(1 - c_rl[ok] / c[ok]))
                # rounded first, so that a tie never prints as -0.0
                mac(f"Vs{name}Gain{tag}", f(round(100 * gain, 1) + 0.0, 1))
                mac(f"Vs{name}Excess{tag}", f(round(-100 * gain, 1) + 0.0, 1))
                mac(f"Vs{name}P{tag}", ptext(pval(c_rl[ok], c[ok])))
            if name == "Rules" and len(rl) > 1:
                # every seed on its own against the rules
                st = []
                for k in rl:
                    o = np.isfinite(curves[k]) & np.isfinite(c)
                    st.append((int(np.sum(curves[k][o] < c[o])),
                               100 * float(np.mean(1 - curves[k][o] / c[o])),
                               pval(curves[k][o], c[o])))
                mac(f"VsRulesWinLo{tag}", min(x[0] for x in st))
                mac(f"VsRulesWinHi{tag}", max(x[0] for x in st))
                mac(f"VsRulesGainLo{tag}", f(min(x[1] for x in st), 1))
                mac(f"VsRulesGainHi{tag}", f(max(x[1] for x in st), 1))
                for i, x in enumerate(st):
                    mac(f"VsRulesPSeed{'ABC'[i]}{tag}", ptext(x[2]))
            if name == "Rules":
                # the rules without their uncompensated variants: what the
                # comparison would have shown with the MED-optimal constant
                rk = [d for d in fam["rules"]
                      if not d["row"].get("netlist", "").endswith("_K0.v")]
                c_k = TM.curve(rk, cost, GRID, key)
                okk = np.isfinite(c_rl) & np.isfinite(c_k)
                mac(f"VsRulesKWin{tag}", int(np.sum(c_rl[okk] < c_k[okk])))
                mac(f"VsRulesKGain{tag}",
                    f(100 * float(np.mean(1 - c_rl[okk] / c_k[okk])), 1))
            # the same below and from 1% on
            for half, sel in (("Tight", GRID < 1e-2), ("Loose", GRID >= 1e-2)):
                o = ok & sel
                mac(f"Vs{name}Win{half}{tag}", int(np.sum(c_rl[o] < c[o])))
                mac(f"Vs{name}N{half}{tag}", int(np.sum(o)))
                if o.any():
                    mac(f"Vs{name}Gain{half}{tag}",
                        f(100 * float(np.mean(1 - c_rl[o] / c[o])), 1))
        # the extension of OPACT's ILP, outside the regret pool
        ext = [d for d in D.get("opact_t", []) if d.get("exhaustive") and key in d]
        if ext:
            c = TM.curve(ext, cost, GRID, key)
            ok = np.isfinite(c_main) & np.isfinite(c)
            mac(f"VsOpactTWin{tag}", int(np.sum(c_main[ok] < c[ok])))
            mac(f"VsOpactTLose{tag}", int(np.sum(c_main[ok] > c[ok])))
            gain = float(np.mean(1 - c_main[ok] / c[ok]))
            mac(f"VsOpactTGain{tag}", f(round(100 * gain, 1) + 0.0, 1))
            mac(f"VsOpactTP{tag}", ptext(pval(c_main[ok], c[ok])))
    # the range of OPACT's designs: the most and the least accurate
    if fam.get("opact"):
        loose = max(fam["opact"], key=lambda d: d[key])
        cheap = min(fam["opact"], key=lambda d: cost(d))
        mac(f"OpactLooseMRED{tag}", f(100 * loose[key], 1))
        mac(f"OpactMinx{tag}", f(cost(cheap) / y_ref, 2))
    for name, members in (("Rl", rl), ("RlTopOne", rl1), ("RlKappa", rlk),
                          ("RlSlackOne", rlt),
                          ("Nsga", nsga), ("NsgaRules", nsgar),
                          ("Opact", ["opact"]),
                          ("Floor", ["floor"]), ("Lib", ["library"]),
                          ("Evo", ["evoapprox"]), ("Rules", ["rules"]),
                          ("Ga", ["ga"])):
        members = [m for m in members if m in reg]
        if members:
            med = [np.nanmedian(np.where(np.isfinite(reg[m]), reg[m], np.nan))
                   for m in members]
            mac(f"Reg{name}{tag}", f(100 * float(np.median(med)), 1))
    hv = {k: TM.hypervolume(v, cost, y_ref, key=key) for k, v in fam.items()}
    allv = [d for v in fam.values() for d in v]
    hv_all = TM.hypervolume(allv, cost, y_ref, key=key)
    for name, members in (("Rl", rl), ("RlTopOne", rl1), ("RlKappa", rlk),
                          ("RlSlackOne", rlt),
                          ("Nsga", nsga), ("NsgaRules", nsgar),
                          ("Opact", ["opact"]),
                          ("Floor", ["floor"]), ("Lib", ["library"]),
                          ("Evo", ["evoapprox"]), ("Rules", ["rules"]),
                          ("Ga", ["ga"])):
        members = [m for m in members if m in hv]
        if members:
            mac(f"Hv{name}{tag}",
                f(100 * float(np.median([hv[m] for m in members])) / hv_all, 1))
    # RL against the floor, median over seeds of the mean relative gap
    if "floor" in curves and rl:
        gaps = []
        for k in rl:
            ok = np.isfinite(curves[k]) & np.isfinite(curves["floor"])
            gaps.append(float(np.mean(1 - curves[k][ok] / curves["floor"][ok])))
        mac(f"GainFloor{tag}", f(100 * float(np.median(gaps)), 1))
        lose = [float(GRID[i]) for k in rl for i in range(len(GRID))
                if np.isfinite(curves[k][i]) and curves["floor"][i] < curves[k][i]]
        mac(f"FloorBeatsMax{tag}", f(100 * max(lose), 2) if lose else "none")
    return dict(curves=curves, reg=reg, oracle=oracle, hv=hv, hv_all=hv_all,
                fam=fam, key=key)


def opact_stats(D):
    """OPACT's designs as generated, with the authors' Kogge-Stone adder, and
    with the final adder of the other families (collect_opact_orig.py): the
    same error, checked here on all operand pairs, and the change in cost."""
    ds = [d for d in D["opact"] if d.get("exhaustive")]
    ks = {d["row"]["netlist"]: d for d in ds
          if d["row"].get("adder", "ks") == "ks"}
    pairs = [(ks[d["row"]["netlist"].replace("_add.v", ".v")], d) for d in ds
             if d["row"].get("adder") == "add"
             and d["row"]["netlist"].replace("_add.v", ".v") in ks]
    if not pairs:
        return
    assert all(a["MRED"] == b["MRED"] and a["WCE"] == b["WCE"]
               for a, b in pairs), "adder variants differ in error"
    rel = lambda k: [b[k] / a[k] - 1 for a, b in pairs]  # noqa: E731
    mac("OpactAddADP", f(100 * float(np.mean(rel("adp"))), 0))
    mac("OpactAddDelay", f(100 * float(np.mean(rel("delay"))), 0))
    mac("OpactAddArea", f(-100 * float(np.mean(rel("area"))), 0))
    pe = [(a, b) for a, b in pairs if np.isfinite(TM.EOP(a))
          and np.isfinite(TM.EOP(b))]
    if pe:
        mac("OpactAddEopLess", f(100 * float(np.mean([1 - TM.EOP(b) / TM.EOP(a)
                                                      for a, b in pe])), 0))
    op = TD._load(os.path.join(TD.TC, "opact_orig.json"))
    if op:
        mac("OpactNtimeout", op["meta"].get("n_timeout", 0))
        if op["meta"].get("n_timeout"):
            mac("OpactStopMin", f(op["meta"]["timeout_seconds"] / 60, 0))


BUDGET_COLS = [("library", "Library"), ("evoapprox", "EvoApproxLib"),
               ("floor", "Floor"), ("rules", "Rules"), ("ga", "GA"),
               ("opact", "OPACT"),
               ("nsga2", "NSGA-II"), ("nsga2r", "Seeded NSGA-II"),
               ("rl", "Ours")]


def budget_table(res_adp, res_eop):
    """Representative budgets: best ADP (upper block) and energy per
    operation (lower block) per family, in one table (NSGA-II and the
    policies: median over seeds)."""
    if res_adp is None:
        return
    cols = BUDGET_COLS
    # the cost of each block, rotated, in a first column; the second header
    # row gets its empty cell too
    head = budget_head(cols).replace("\\\\\n & ", "\\\\\n & & ", 1)
    blocks = [("ADP\\\\($\\mu$m$^2{\\cdot}$ns)", budget_rows(res_adp, "ADP"))]
    if res_eop is not None:
        blocks.append(("Energy per\\\\operation (pJ)",
                       budget_rows(res_eop, "EOP")))
    parts = []
    for label, rows in blocks:
        first = (f"\\multirow{{{len(rows)}}}{{*}}{{\\rotatebox[origin=c]{{90}}"
                 f"{{\\shortstack{{{label}}}}}}}")
        parts.append("\n".join((first if k == 0 else "") + " & " + r
                               for k, r in enumerate(rows)))
    write_tex("tab_budget.tex", TAB_BUDGET.replace("@@HEAD@@", head)
              .replace("@@ROWS@@", "\n\\midrule\n".join(parts))
              .replace("@@COLS@@", "c" + "r" * (len(cols) + 1)))


# the references of the baselines in the tables by family
BUDGET_REFS = {"library": "ref:amlib,ref:mulapprox",
               "evoapprox": "ref:evoapproxlib", "floor": "ref:dadda,ref:wallace",
               "rules": "ref:momeni,ref:strollo", "ga": "ref:goldberg",
               "nsga2": "ref:nsga2", "nsga2r": "ref:nsga2", "opact": "ref:opact"}


def budget_head(cols):
    """Header of the tables by budget and family: the names, and the
    references of the baselines on a second row."""
    return " & ".join(n for _, n in cols) + " \\\\\n & " + " & ".join(
        f"\\cite{{{BUDGET_REFS[c]}}}" if c in BUDGET_REFS else ""
        for c, _ in cols)


def budget_rows(res, cname):
    """Rows of one cost: the median over seeds for the policies and NSGA-II,
    bold where the row is lowest."""
    curves = res["curves"]
    cols = BUDGET_COLS
    L = []
    for e in REPS:
        i = int(np.argmin(np.abs(np.log(GRID) - np.log(e))))
        vals = {}
        for c, _ in cols:
            ks = [k for k in curves if k == c or k.startswith(c + "-")]
            # a seed without a feasible design counts as infinitely costly,
            # so that the median stays monotone in the budget
            v = [curves[k][i] for k in ks]
            med = float(np.median(v)) if v else np.inf
            vals[c] = (med, min(v), max(v)) if np.isfinite(med) else None
        best = min((v[0] for v in vals.values() if v), default=np.inf)
        cells = [f"{100 * GRID[i]:.2g}"]
        for c, _ in cols:
            v = vals[c]
            if v is None:
                cells.append("---")
                continue
            s = f"{v[0]:.0f}" if cname == "ADP" else f"{v[0]:.2f}"
            if v[0] <= best * (1 + 1e-9):
                s = f"\\textbf{{{s}}}"
            cells.append(s)
        L.append(" & ".join(cells) + " \\\\")
    return L


TAB_BUDGET = r"""\begin{table*}[t]
\caption{Lowest ADP and energy per operation that meet the MRED budget under
P1, with exhaustive error, in bold the lowest of the row (both NSGA-II
variants and the policy: median of three seeds).}
\label{tab:budget}
\centering\footnotesize
\setlength{\tabcolsep}{5pt}
\begin{tabular}{@@COLS@@}
\toprule
 & $\epsilon$ (\%) & @@HEAD@@\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table*}
"""


# ---------------------------------------------------------------------------
# measurement methodology
# ---------------------------------------------------------------------------

def methodology(D):
    ex = D["exact"]
    dd = ex["dadda"]
    old = ex["greedy EX4:2"]
    mac("OldRefADPx", f(old["adp"] / dd["adp"], 1))
    mac("OldRefDelayx", f(old["delay"] / dd["delay"], 1))
    mac("DaddaADP", f(dd["adp"], 0))
    mac("DaddaDelay", f(dd["delay"], 3))
    mac("GreedyFADelay", f(ex["greedy EX3:2"]["delay"], 3))
    mac("GreedyFAADP", f(ex["greedy EX3:2"]["adp"], 0))
    if "p_dly" in dd:
        mac("DaddaPsim", f(1e3 * dd["p_dly"], 2))
        mac("DaddaPzero", f(1e3 * dd["p_zero"], 2))
        mac("DaddaPvl", f(1e3 * dd["p_vl"], 2))
        mac("DaddaEop", f(dd["e_op"], 2))
    with open(os.path.join(HERE, "cell_char.json")) as fh:
        char = json.load(fh)
    mac("ExFourDelayx", f(char["EX4:2"]["delay"] / char["EX3:2"]["delay"], 1))
    mac("ExFourAreax", f(char["EX4:2"]["area"] / char["EX3:2"]["area"], 1))
    lib1 = [d for d in D["lib"] if d.get("ok")]
    mac("NbaseDomByDadda", sum(1 for d in lib1 if d["adp"] >= dd["adp"]))
    mac("NbaseOne", len(lib1))
    # Dadda is the smallest exact tree, Wallace the fastest and the one with
    # the lowest ADP; an exact tree dominates every library design that is not
    # cheaper than it
    wt = ex["wallace"]
    mac("WallaceADP", f(wt["adp"], 0))
    mac("WallaceADPGain", f(100 * (1 - wt["adp"] / dd["adp"]), 0))
    mac("NbaseDomByWallace", sum(1 for d in lib1 if d["adp"] >= wt["adp"]))
    L = []
    for key, label in (("greedy EX4:2", "Greedy 4:2 (prev.\\ ref.)"),
                       ("greedy EX3:2", "Greedy FA (env.)"),
                       ("dadda", "Dadda~\\cite{ref:dadda}"),
                       ("wallace", "Wallace~\\cite{ref:wallace}")):
        r = ex[key]
        p = (f"{1e3 * r['p_dly']:.2f} & {r['e_op']:.2f} & {1e3 * r['p_vl']:.1f}"
             if "p_dly" in r else "--- & --- & ---")
        L.append(f"{label} & {r['cells']} & {r['area']:.0f} & {r['delay']:.3f} & "
                 f"{r['adp']:.0f} & {p} \\\\")
    write_tex("tab_exact.tex", TAB_EXACT.replace("@@ROWS@@", "\n".join(L)))

    # sampled versus exhaustive MRED
    allv = (D["floor"] + [d for v in D["rl_raw"].values() for d in v]
            + [d for v in D["rlk_raw"].values() for d in v]
            + [d for d in D["lib"] if d.get("ok")])
    comp = [(d["sampled_MRED"], d["MRED"], d.get("K") or 0) for d in allv
            if d.get("exhaustive") and d.get("sampled_MRED")
            and d["sampled_MRED"] > 1e-7 and d["MRED"] > 1e-7]
    if comp:
        rk = [e / s for s, e, K in comp if K]
        r0 = [e / s for s, e, K in comp if not K]
        if rk:
            mac("SampRatioMed", f(float(np.median(rk)), 2))
            mac("SampRatioLo", f(min(rk), 2))
            mac("SampRatioHi", f(max(rk), 2))
            mac("SampUnderPct", f(100 * (1 - 1 / float(np.median(rk))), 0))
        if r0:
            mac("SampRatioZeroMed", f(float(np.median(r0)), 3))
        write_dat("sampled_vs_exh.dat", [(100 * e, e / s, 1 if K else 0)
                                         for s, e, K in comp],
                  ["mred_pct", "ratio", "comp"])
        for tag, keep in (("k", True), ("0", False)):
            write_dat(f"sampled_vs_exh_{tag}.dat",
                      [(100 * e, e / s) for s, e, K in comp if bool(K) == keep],
                      ["mred_pct", "ratio"])
    mac("NevoDesigns", len(D["evo"]))
    mac("NrulesSyn", len(D["rules"]))
    # accuracy of sampled MRED estimators against exhaustive (est_accuracy.py)
    est = TD._load(os.path.join(TD.TC, "est_accuracy.json"))
    if est:
        mac("EstNdesigns", est["n_designs"])
        for k, name in (("uniform-1k", "UniSmall"), ("uniform-64k", "UniTrain"),
                        ("mixture-1k", "MixSmall"), ("mixture-16k", "MixTerm")):
            mac(f"Est{name}Med", f(est[k]["median"], 2))
            mac(f"Est{name}Lo", f(est[k]["p10"], 2))
            mac(f"Est{name}Hi", f(est[k]["p90"], 2))
    dm = TD._load(os.path.join(TD.TC, "diag_mask.json"))
    if dm:
        over = [r["proxy_MRED"] / r["MRED"] for r in dm]
        mac("ProxyOverLo", f(min(over), 0))
        mac("ProxyOverHi", f(max(over), 0))
        cols = [r["first_blocked"]["col"] for r in dm if r["first_blocked"]]
        mac("ProxyBlocked", f"{len(cols)}/{len(dm)}")
        if cols:
            mac("ProxyColLo", min(cols))
            mac("ProxyColHi", max(cols))
    # vectorless versus simulated power
    pw = [d for d in (D["floor"] + D["lib"] + [x for v in D["rl"].values()
                                                for x in v]
                      + [x for v in D["rlk"].values() for x in v])
          if "p_dly" in d and d["p_dly"] > 0]
    if pw:
        r = [d["p_vl"] / d["p_dly"] for d in pw]
        mac("VlRatioMed", f(float(np.median(r)), 1))
        mac("VlRatioLo", f(min(r), 1))
        mac("VlRatioHi", f(max(r), 1))
        g = [d["p_dly"] / d["p_zero"] for d in pw if d["p_zero"] > 0]
        mac("GlitchMed", f(100 * (float(np.median(g)) - 1), 0))
        from scipy.stats import spearmanr
        mac("VlSpearman", f(float(spearmanr([d["p_vl"] for d in pw],
                                            [d["p_dly"] for d in pw])[0]), 2))
        write_dat("power_vl_sim.dat",
                  [(1e3 * d["p_vl"], 1e3 * d["p_dly"],
                    {"library": 0, "floor-dadda": 1, "floor-wallace": 1,
                     "rl": 2, "rl-kappa": 2}.get(d["family"], 3))
                   for d in pw],
                  ["p_vl_mw", "p_sim_mw", "fam"])


TAB_EXACT = r"""\begin{table}[t]
\caption{Exact 16-bit multipliers in the identical flow and with the
identical CPA.}
\label{tab:exact}
\centering\footnotesize
\setlength{\tabcolsep}{2.4pt}
\begin{tabular}{lrrrrrrr}
\toprule
Tree & Cells & Area & Delay & ADP & $P$ & $E_\mathrm{op}$ & $P_\mathrm{vl}$\\
 & & ($\mu$m$^2$) & (ns) & & (mW) & (pJ) & (mW)\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


# ---------------------------------------------------------------------------
# policy: constraint satisfaction, training, evaluator, amortization
# ---------------------------------------------------------------------------

def policy_stats(D, mask="sim", sfx=""):
    """Statistics of the policy runs with one mask; macros of the
    kappa-mask runs carry the suffix K, those of the slack-1.0 runs S."""
    run_fmt, res_fmt = TD.RUNS[mask]
    rlkey = {"sim": "rl1", "sim10": "rl10", "kappa": "rlk"}[mask]
    sat, picks, nfs = [], [], []
    for s in SEEDS:
        raw = TD._load(os.path.join(TD.TC, res_fmt.format(s) + ".json"), [])
        picks += [r["best_sample"] == 0 for r in raw if "best_sample" in r]
        nfs += [r["n_feasible_samples"] for r in raw
                if "n_feasible_samples" in r]
        ver = TD._load(os.path.join(TD.TC, res_fmt.format(s)
                                    + "_verified.json"))
        if not raw:
            continue
        nq = len(raw)
        n_samp = sum(1 for r in raw if r.get("feasible"))
        if ver:
            n_exh = sum(1 for r in ver if r.get("verified") and
                        not r.get("repaired"))
            n_rep = sum(1 for r in ver if r.get("repaired"))
            n_fail = sum(1 for r in ver if not r.get("verified"))
            inc = [r["adp"] / r["orig_adp"] - 1 for r in ver
                   if r.get("repaired") and r.get("orig_adp")]
            nver = [r["n_verified"] for r in ver if r.get("repaired")]
            sat.append(dict(seed=s, nq=nq, samp=n_samp, exh=n_exh, rep=n_rep,
                            fail=n_fail, inc=inc, nver=nver))
    if picks:
        mac("GreedyPick" + sfx, f(100 * float(np.mean(picks)), 0))
        mac("FeasSamples" + sfx, f(float(np.median(nfs)), 0))
    # kappa = MRED/NMED (exhaustive) of the final designs and of the floor
    rl = [d for v in D[rlkey].values() for d in v if d.get("exhaustive")
          and d.get("NMED")]
    if rl:
        k = [d["MRED"] / d["NMED"] for d in rl]
        mac("KappaRlLo" + sfx, f(min(k), 0))
        mac("KappaRlMed" + sfx, f(float(np.median(k)), 0))
        mac("KappaRlHi" + sfx, f(max(k), 0))
        u = [d["MRED"] / d["eps"] for d in rl if d.get("eps")]
        mac("UtilMed" + sfx, f(100 * float(np.median(u)), 0))
        mac("UtilMin" + sfx, f(100 * min(u), 0))
    fl = [d for d in D["floor"] if d.get("exhaustive") and 8 <= d["trunc"] <= 19]
    if fl:
        k = [d["MRED"] / d["NMED"] for d in fl]
        mac("KappaFloorLo" + sfx, f(min(k), 0))
        mac("KappaFloorHi" + sfx, f(max(k), 0))
    h = sum(1.0 / i for i in range(1, 1 << 16))
    mac("KappaIndep" + sfx, f(h * h, 0))
    if sat:
        mac("Nqueries" + sfx, sat[0]["nq"])
        mac("SatSampMed" + sfx, f(float(np.median([x["samp"] for x in sat])), 0))
        mac("SatExhMed" + sfx, f(float(np.median([x["exh"] for x in sat])), 0))
        mac("SatRepMed" + sfx, f(float(np.median([x["rep"] for x in sat])), 0))
        mac("SatFailMax" + sfx, max(x["fail"] for x in sat))
        inc = [v for x in sat for v in x["inc"]]
        if inc:
            mac("RepairIncMed" + sfx, f(100 * float(np.median(inc)), 1))
        nv = [v for x in sat for v in x["nver"]]
        if nv:
            mac("RepairVerMed" + sfx, f(float(np.median(nv)), 0))
            mac("RepairVerMax" + sfx, max(nv))
        L = [f"{x['seed']} & {x['nq']} & {x['samp']} & {x['exh']} & "
             f"{x['rep']} & {x['fail']} \\\\" for x in sat]
        write_tex(f"tab_csat{sfx.lower()}.tex", TAB_CSAT.replace("@@ROWS@@", "\n".join(L)))

    # training curves, timing and the evaluator's out-of-sample errors
    hold, tms, tt, nsyn, neps = [], [], [], [], []
    feas_it, cap_it, lam_end, cost_end = [], [], [], []
    cost_first, ten_ep, early, feas_first = [], [], [], []
    for s in SEEDS:
        lg = TD._load(os.path.join(HERE, "runs", "tcad", run_fmt.format(s),
                                   "log.json"))
        if not lg:
            continue
        L_ = lg["log"]

        def smooth(v, w=9):                      # centred moving average
            v = np.asarray(v, dtype=float)
            k = np.ones(w)
            return (np.convolve(v, k, "same") /
                    np.convolve(np.ones_like(v), k, "same"))
        cs = smooth([r["cost"] for r in L_])
        fs = smooth([r["feas"] for r in L_])
        write_dat(f"train{sfx.lower()}_s{s}.dat",
                  [(r["ep"], r["cost"], r["feas"], r.get("lam", np.nan),
                    r.get("kappa", np.nan), cs[i], fs[i])
                   for i, r in enumerate(L_)],
                  ["ep", "cost", "feas", "lam", "kappa", "cost_s", "feas_s"])
        # feasible fraction per iteration after the first 20, the iteration
        # at which the mean multiplier reaches 99% of its cap (8), and its
        # final value
        feas_it += [r["feas"] for r in L_[20:]]
        cost_end.append(float(np.mean([r["cost"] for r in L_[-10:]])))
        # the cost of the first iteration, the first episode at which the
        # moving average comes within 10% of the cost at the end of the run,
        # and the calibration's predictions of the first 50 synthesized
        # designs (the first 8 have no calibration yet)
        cost_first.append(L_[0]["cost"])
        feas_first.append(L_[0]["feas"])
        ten_ep.append(next(r["ep"] for i, r in enumerate(L_)
                           if cs[i] <= 1.1 * cost_end[-1]))
        early += [h for h in lg.get("holdout", []) if 8 <= h["n_before"] < 50]
        lam = [float(np.mean(r["lam"])) for r in L_ if r.get("lam") is not None]
        hit = [i for i, v in enumerate(lam) if v >= 0.99 * 8.0]
        cap_it.append(hit[0] if hit else None)
        if lam:
            lam_end.append(lam[-1])
        hold += [h for h in lg.get("holdout", []) if h["n_before"] >= 8]
        tms.append(lg.get("tm", {}))
        tt.append(lg["log"][-1]["t"])
        nsyn.append(lg["nsynth"])
        neps.append(lg["log"][-1]["ep"])
        mac("Kappa" + sfx + "ABC"[s], f(lg["kappa_final"], 0))
    if feas_it:
        mac("TrainFeasLo" + sfx, f(100 * float(np.percentile(feas_it, 10)), 0))
        mac("TrainFeasHi" + sfx, f(100 * float(np.percentile(feas_it, 90)), 0))
    if cap_it and all(c is not None for c in cap_it):
        mac("LamCapIt" + sfx, max(cap_it))
    if cost_end:                    # normalized training cost, last 10 iters
        mac("TrainCostEnd" + sfx, f(float(np.median(cost_end)), 2))
    if feas_first:
        mac("TrainFeasFirstLo" + sfx, f(100 * min(feas_first), 0))
        mac("TrainFeasFirstHi" + sfx, f(100 * max(feas_first), 0))
    if cost_first and not sfx:
        mac("TrainCostFirstLo", f(min(cost_first), 2))
        mac("TrainCostFirstHi", f(max(cost_first), 2))
        mac("TrainTenLo", min(ten_ep))
        mac("TrainTenHi", max(ten_ep))
    if lam_end:
        v = float(np.median(lam_end))
        if v >= 0.01:
            mac("LamEnd" + sfx, f"{v:.2g}")
        else:                                   # LaTeX scientific notation
            e = int(np.floor(np.log10(v))) if v > 0 else 0
            mac("LamEnd" + sfx, f"${v / 10 ** e:.1f}\\times10^{{{e}}}$"
                if v > 0 else "0")
    if nsyn:
        ns, ne = float(np.median(nsyn)), float(np.median(neps))
        (mac if sfx else mac_re)("NsynthTrain" + sfx, f(ns, 0))
        (mac if sfx else mac_re)("NepTrain" + sfx, f(ne, 0))
        (mac if sfx else mac_re)("SynthPct" + sfx, f(100 * ns / ne, 1))
        (mac if sfx else mac_re)("SynthSaving" + sfx, f(ne / ns, 0))
    if tt:
        mac("Ttrain" + sfx, f(float(np.median(tt)) / 60, 0))
        e = TD._load(os.path.join(HERE, "runs", "tcad", run_fmt.format(0),
                                  "log_ep2560.json"))
        if e:
            mac("TtrainHalf" + sfx, f(e["log"][-1]["t"] / 60, 0))
    if mask in ("sim", "sim10"):
        # the continued runs (episodes 5121-10240): curves with the episode
        # count carried on, and the training time of both phases together
        # (the slack-1.0 runs were continued for Fig. 6 only)
        cont = {"sim": ("sim08c_s{}", "trainc"), "sim10": ("simc_s{}", "trainsc")}
        cfmt, cdat = cont[mask]
        tl, ce_long, lam_cmin = [], [], []
        slack_end, cost_sd, late = [], [], []
        for s in SEEDS:
            lg = TD._load(os.path.join(HERE, "runs", "tcad", cfmt.format(s),
                                       "log.json"))
            l0 = TD._load(os.path.join(HERE, "runs", "tcad", run_fmt.format(s),
                                       "log.json"))
            if not lg or not l0 or not lg["log"]:
                continue
            off = l0["log"][-1]["ep"]
            L_ = lg["log"]
            k = np.ones(9)
            sm = [np.convolve(v, k, "same") / np.convolve(np.ones_like(v), k,
                                                         "same")
                  for v in (np.array([r["cost"] for r in L_], dtype=float),
                            np.array([r["feas"] for r in L_], dtype=float))]
            write_dat(f"{cdat}_s{s}.dat",
                      [(off + r["ep"], r["cost"], r["feas"],
                        r.get("lam", np.nan), sm[0][i], sm[1][i])
                       for i, r in enumerate(L_)],
                      ["ep", "cost", "feas", "lam", "cost_s", "feas_s"])
            tl.append(l0["log"][-1]["t"] + L_[-1]["t"])
            ce_long.append(float(np.mean([r["cost"] for r in L_[-10:]])))
            # the unused fraction of the budget, (eps - MRED) / eps, over
            # the last ten iterations, the spread of the cost over the last
            # 40, and the calibration's predictions of the designs
            # synthesized in this run
            slack_end.append(float(np.mean([r["slack"] for r in L_[-10:]])))
            cost_sd.append(float(np.std([r["cost"] for r in L_[-40:]])))
            late += lg.get("holdout", [])
            lam_c = [float(np.mean(r["lam"])) for r in L_
                     if r.get("lam") is not None]
            if lam_c:
                lam_cmin.append(min(lam_c))
            if s == 0 and mask == "sim":
                mac("NepTrainLong", off + L_[-1]["ep"])
        if len(tl) == len(SEEDS) and mask == "sim10":
            # the slack-1.0 runs continued: cost of the last ten iterations,
            # and the lowest mean multiplier over the continuation
            mac("TrainCostEndLongS", f(float(np.median(ce_long)), 2))
            mac("LamContMinS", f(min(lam_cmin), 2))
            # the text: the mean MRED of the episodes exceeds the budget at
            # the end of training in every seed
            assert all(v < 0 for v in slack_end), slack_end
        if len(tl) == len(SEEDS) and mask == "sim":
            mac("TtrainLong", f(float(np.median(tl)) / 60, 0))
            # normalized training cost of the last ten iterations
            mac("TrainCostEndLong", f(float(np.median(ce_long)), 2))
            mac("TrainSlackLo", f(100 * min(slack_end), 0))
            mac("TrainSlackHi", f(100 * max(slack_end), 0))
            mac("TrainCostSd", f(float(np.median(cost_sd)), 2))
            # out-of-sample errors of the calibration early in the first
            # run and over the second; the text says that they fall
            for t, T in (("area", "Area"), ("delay", "Delay"),
                         ("power", "Power")):
                v = []
                for name, H in (("Early", early), ("Late", late)):
                    pr = np.array([h["pred"][t] for h in H])
                    y = np.array([h["real"][t] for h in H])
                    v.append(100 * float(np.mean(np.abs(pr - y) / y)))
                    mac(f"Cal{name}{T}", f(v[-1], 1))
                assert v[1] < v[0], t
    if hold:
        from scipy.stats import spearmanr, kendalltau
        for t, T in (("area", "Area"), ("delay", "Delay"), ("power", "Power")):
            p = np.array([h["pred"][t] for h in hold])
            q = np.array([h["raw"][t] for h in hold])
            y = np.array([h["real"][t] for h in hold])
            mac(f"Oos{T}{sfx}", f(100 * float(np.mean(np.abs(p - y) / y)), 1))
            mac(f"Raw{T}{sfx}", f(100 * float(np.mean(np.abs(q - y) / y)), 1))
            mac(f"Rho{T}{sfx}", f(float(spearmanr(p, y)[0]), 2))
            mac(f"Tau{T}{sfx}", f(float(kendalltau(p, y)[0]), 2))
        mac("Nholdout" + sfx, len(hold))
    if tms:
        keys = ("rollout", "t1", "t2", "ppo", "dual", "calfit")
        tot = {k: float(np.median([t.get(k, 0) for t in tms])) for k in keys}
        s3 = float(np.median([t.get("t3_async", 0) for t in tms]))
        main = sum(tot.values())
        for k, n in (("rollout", "Rollout"), ("t1", "Tone"), ("ppo", "Ppo")):
            mac(f"Tm{n}{sfx}", f(100 * tot[k] / main, 0))
        mac("TmSynthCpu" + sfx, f(s3 / 60, 0))


def topk_stats(D):
    """The revised protocol: candidates per query, how many meet the budget
    on all operand pairs, which T2 rank the answer had, and how much of its
    budget the answer uses."""
    ans = [d for v in D["rl_ans"].values() for d in v]
    cand = [d for v in D["rl"].values() for d in v if not d.get("repaired")]
    if not ans:
        return
    ok = [d for d in ans if d.get("exhaustive") and d["MRED"] <= d["eps"]]
    mac("AnsN", len(ans))
    mac("AnsExh", len(ok))
    mac("AnsUnrep", len(ans) - len(ok))
    # queries none of whose candidates met the budget, and of those the
    # ones the repair step answered
    mac("AnsNoCand", sum(1 for d in ans if d["n_ok"] == 0))
    mac("AnsRepaired", sum(1 for d in ok if d.get("repaired")))
    rv = [d["row"].get("n_verified", 1) for d in ok if d.get("repaired")]
    if rv:
        mac("AnsRepairVerMax", max(rv))
        mac("AnsRepairSec", f(max(d["row"].get("repair_seconds", 0)
                                  for d in ok if d.get("repaired")), 0))
    mac("CandMed", f(float(np.median([d["n_cand"] for d in ans])), 0))
    mac("CandOkMed", f(float(np.median([d["n_ok"] for d in ans])), 0))
    mac("CandN", len(cand))
    mac("CandCompN", sum(1 for d in cand if d.get("K")))
    ok = [d for d in ok if not d.get("repaired")]
    r0 = [d["row"]["rank"] == 0 for d in ok]
    mac("AnsRankZero", f(100 * float(np.mean(r0)), 0))
    u = [d["MRED"] / d["eps"] for d in ok]
    mac("AnsUtilMed", f(100 * float(np.median(u)), 0))
    mac("AnsUtilMin", f(100 * min(u), 0))
    # queried at 1.25 eps, the feasible rollouts judged against eps itself
    mult = {d["row"].get("query_mult") for d in cand}
    if len(mult) == 1:
        mac("QueryMult", f(mult.pop(), 2))


PROTO = (("TopOneEps", "sim08_s{}", None, "top-1 at $\\epsilon$", 5120),
         ("TopOneShort", "sim08_s{}", 0, "top-1 at $\\epsilon/\\rho$", 5120),
         ("TopEightShort", "sim08_s{}", 8, "top-8 at $\\epsilon/\\rho$", 5120),
         ("TopOneLong", "sim08c_s{}", 0, "top-1 at $\\epsilon/\\rho$", 10240),
         ("TopEightLong", "sim08c_s{}", 8, "top-8 at $\\epsilon/\\rho$", 10240))


def protocol_table(D, res):
    """The policy queried as in the conference version (one design per query
    at eps, verified and repaired), at eps / rho with only the best estimate
    synthesized, and at eps / rho with eight candidates synthesized, after
    5120 and 10240 episodes; both query sets, against the rules (median
    curve over the seeds, P1, ADP)."""
    if res is None:
        return
    fam, key = families(D, "P1")
    r = TM.curve(fam["rules"], TM.ADP, GRID, key)
    orc = res["oracle"]
    L = []
    for tag, run, k, label, ep in PROTO:
        curves, nsyn, regs = [], [], []
        for s in SEEDS:
            if k is None:
                ds = fam[f"rl1-s{s}"]
                n = sum(1 for d in D["rl1"][s])
            else:
                ds = [d for d in TD.topk_designs(seeds=(s,), run_fmt=run)
                      if d.get("exhaustive") and (k > 1 or
                                                  d["row"].get("rank") == 0)]
                n = len(ds)
            if not ds:
                continue
            c = TM.curve(ds, TM.ADP, GRID, key)
            curves.append(c)
            nsyn.append(n)
            rg = c / orc - 1
            regs.append(np.nanmedian(np.where(np.isfinite(rg), rg, np.nan)))
        if len(curves) < len(SEEDS):
            continue
        c = np.median(np.vstack(curves), axis=0)
        ok = np.isfinite(c) & np.isfinite(r)
        win = int(np.sum(c[ok] < r[ok]))
        gain = 100 * float(np.mean(1 - c[ok] / r[ok]))
        p = pval(c[ok], r[ok])
        reg = 100 * float(np.median(regs))
        mac(f"Proto{tag}Win", win)
        mac(f"Proto{tag}Gain", f(round(gain, 1) + 0.0, 1))
        mac(f"Proto{tag}P", ptext(p))
        mac(f"Proto{tag}Reg", f(reg, 1))
        mac(f"Proto{tag}Nsyn", f(float(np.median(nsyn)), 0))
        # the table's Delta ADP is the policy's mean ADP relative to the rules
        L.append(f"{label} & {ep} & {np.median(nsyn):.0f} & {win}/{int(ok.sum())}"
                 f" & ${round(-gain, 1) + 0.0:+.1f}$ & {p} & {reg:.1f} \\\\")
    if L:
        write_tex("tab_proto.tex", TAB_PROTO.replace("@@ROWS@@", "\n".join(L)))


TAB_PROTO = r"""\begin{table}[t]
\caption{Inference protocol and training length (three seeds, P1, both query
sets, against the rules \cite{ref:momeni,ref:strollo} over the 32 budgets).}
\label{tab:proto}
\centering\footnotesize
\setlength{\tabcolsep}{2.5pt}
\begin{tabular}{lrrrrrr}
\toprule
Query & Episodes & Synth. & Wins & $\Delta$ADP (\%) & $p$ & Regret (\%)\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


TAB_CSAT = r"""\begin{table}[t]
\caption{Constraint satisfaction over the 64 queries of each seed. Sampled: the
returned design meets $\epsilon$ on $2^{22}$ pairs; exhaustive: on all
$2^{32}$ pairs; repaired: met after verification and repair.}
\label{tab:csat}
\centering\footnotesize
\begin{tabular}{rrrrrr}
\toprule
Seed & Queries & Sampled & Exhaustive & Repaired & Unrepaired\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


def amortization(D):
    rows = {}
    run_fmt, res_fmt = TD.RUNS["sim"]
    for s in SEEDS:
        lg = TD._load(os.path.join(HERE, "runs", "tcad", run_fmt.format(s),
                                   "log.json"))
        raw = TD._load(os.path.join(TD.TC, res_fmt.format(s) + ".json"), [])
        # the revised protocol: one time per query (its candidates share it),
        # plus the time of the repair step where it was invoked; the
        # cumulative-cost model uses mean times per query
        qt = {(d["pref"], _qkey(d)): d["row"]["seconds"]
              for d in D["rl"][s] if "seconds" in d["row"]}
        for d in D["rl"][s]:
            if d.get("repaired") and (d["pref"], _qkey(d)) in qt:
                qt[(d["pref"], _qkey(d))] += d["row"].get("repair_seconds", 0)
        if lg and qt:
            t = lg["log"][-1]["t"]
            if MAIN_RUN != run_fmt:             # continued: both phases
                lc = TD._load(os.path.join(HERE, "runs", "tcad",
                                           MAIN_RUN.format(s), "log.json"))
                t += lc["log"][-1]["t"]
            rows.setdefault("rl_train", []).append(t)
            rows.setdefault("rl_query", []).append(
                float(np.mean(list(qt.values()))))
        if raw:
            rows.setdefault("rl_query1", []).append(
                float(np.mean([r["seconds"] for r in raw if "seconds" in r])))
        ns = TD._load(os.path.join(TD.TC, f"{NSGA_U}_s{s}.json"))
        if ns:
            rows.setdefault("mo_archive", []).append(ns["meta"]["seconds"])
            rows.setdefault("mo_query", []).append(float(np.mean(
                [r["seconds"] for r in ns["rows"] if "seconds" in r])))
            if s == 0:
                mac("NsgaBudget", ns["meta"]["budget"])
        nr = TD._load(os.path.join(TD.TC, f"{NSGA_R}_s{s}.json"))
        if nr:
            rows.setdefault("mor_archive", []).append(nr["meta"]["seconds"])
            if s == 0:
                mac("NsgaRulesBudget", nr["meta"]["budget"])
                mac("NsgaRulesSeeded", nr["meta"]["n_seeded"])
                mac("NsgaRulesExact", nr["meta"]["n_seeded_exact"])
    ga = TD._load(os.path.join(TD.TC, "ga_s0.json"))
    if ga:
        rows["ga"] = [float(np.mean([r["seconds"] for r in ga["rows"]]))]
    med = {k: float(np.median(v)) for k, v in rows.items()}
    if "rl_query" in med:
        mac("TqueryEval", f(med["rl_query"], 0))
    # the policy's queries and the GA measured back to back on the same four
    # budgets (chain_timing.sh), so that both see the same machine load; the
    # times of the evaluation runs above depend on what else was running
    tr = TD._load(os.path.join(TD.TC, "timing_rl.json"))
    tg = TD._load(os.path.join(TD.TC, "timing_ga.json"))
    if tr and tg and "rl_query" in med:
        tr = tr["rows"] if isinstance(tr, dict) else tr
        qt = {f"{r['eps']:.6e}": r["seconds"] for r in tr if "seconds" in r}
        med["rl_query"] = float(np.mean(list(qt.values())))
        med["ga"] = float(np.mean([r["seconds"] for r in tg["rows"]
                                     if "seconds" in r]))
        mac("Ntiming", len(qt))
    # exhaustive verification (time_exh.py, measured in the same session):
    # a query of the policy verifies its synthesized candidates in increasing
    # order of cost until one meets the budget (the answer of Section
    # III-E); the GA, an archive lookup and OPACT verify one design
    tx = TD._load(os.path.join(TD.TC, "timing_exh.json"), {})
    tv = tx.get("rl", {}).get("seconds")
    if tv and "rl_query" in med:
        nv = [k for s in SEEDS for k in n_verify(D["rl"][s])]
        med["rl_query"] += float(np.mean(nv)) * tv
        mac("Tverify", f(tv, 0))
        mac("NverifyMean", f(float(np.mean(nv)), 1))
        mac("NverifyOne", f(100 * float(np.mean([k == 1 for k in nv])), 0))
        if "ga" in med:
            med["ga"] += tx.get("ga", {}).get("seconds", tv)
        if "mo_query" in med:
            med["mo_query"] += tv
    # the repair step, where it was needed, averaged over all queries of the
    # evaluation grid (the timing budgets above needed none)
    rep = [d["row"].get("repair_seconds", 0.0) for s in SEEDS
           for d in D["rl"][s] if d.get("repaired")]
    nans = sum(len(v) for v in D["rl_ans"].values())
    if rep and nans and "rl_query" in med:
        med["rl_query"] += sum(rep) / nans
        mac("TrepairMean", f(sum(rep) / nans, 1))
    # OPACT as the comparison uses it is an archive: the sweep of the
    # authors' code, built once, answers every budget by lookup (and one
    # verification).  Used per query it needs at least one run (allocation
    # ILP, connection-order MIP, Verilog generation), a synthesis and a
    # verification (a lower bound: the search over the bound and the stage
    # count is not counted)
    op = TD._load(os.path.join(TD.TC, "opact_orig.json"))
    if op and tv:
        # the designs as generated (the variants with the other families'
        # adder are the comparison's, not part of OPACT's flow)
        ks = [r for r in op["rows"] if r.get("adder", "ks") == "ks"]
        sv = [r["seconds"] for r in ks]
        sy = [r.get("synth_seconds", 0.0) for r in ks]
        mac("TopactQuery", f(float(np.mean(sv)) + float(np.mean(sy)) + tv, 0))
        mac("TopactSolve", f(float(np.mean(sv)), 0))
        mac("OpactNsolves", op["meta"]["n_runs"])
        mac("OpactNdesigns", op["meta"]["n_designs"])
        if "n_bounds" in op["meta"]:
            mac("OpactNbounds", op["meta"]["n_bounds"])
            mac("OpactTlimit", op["meta"]["time_limit"])
        # sequential time of all runs and of the synthesis of their designs
        med["opact_archive"] = op["meta"]["seconds"] + float(np.sum(sy))
        mac("OpactMin", f(med["opact_archive"] / 60, 0))
    if "rl_train" in med:
        mac("Tquery", f(med["rl_query"], 0))
    if "rl_query1" in med:
        mac("TqueryTopOne", f(med["rl_query1"], 0))
    if "ga" in med:
        mac("Tga", f(med["ga"], 0))
        if "rl_train" in med and med["ga"] > med["rl_query"]:
            qs = med["rl_train"] / (med["ga"] - med["rl_query"])
            mac("Qstar", f(qs, 0))
            # where the two lines of Fig. 1(b) cross, in minutes
            mac("QstarMin", f(round(qs) * med["ga"] / 60, 0))
    if "mo_archive" in med:
        mac("Tarchive", f(med["mo_archive"] / 60, 0))
        mac("TmoQuery", f(med["mo_query"], 0))
    if "mor_archive" in med:
        mac("TarchiveSeeded", f(med["mor_archive"] / 60, 0))
    # the rule grid is an archive too: built once (screened in simulation,
    # the selected designs synthesized), then every query is a lookup
    ru = TD._load(os.path.join(TD.TC, "rules.json"))
    if ru:
        med["rules_archive"] = ru["meta"]["seconds"]
        mac("Trules", f(ru["meta"]["seconds"] / 60, 0))
        mac("RulesNgrid", ru["meta"]["n_grid"])
        mac("RulesNsynth", len(ru["rows"]))
    # an archive whose designs are synthesized pays one verification per
    # lookup; the queries after which it has cost less than the policy
    look = tv or 0.0
    for name, key in (("rules_archive", "Qrules"),
                      ("opact_archive", "QopactArchive")):
        a = med.get(name)
        if a and "rl_train" in med and med["rl_query"] > look:
            q_ = (a - med["rl_train"]) / (med["rl_query"] - look)
            mac(key, f(q_, 0) if q_ > 0 else "0")
    q = np.arange(0, 101)
    cols = []
    for k in ("rl", "mo", "ga", "rules", "opact"):
        if k == "rl" and "rl_train" in med:
            cols.append((med["rl_train"] + q * med["rl_query"]) / 60)
        elif k == "mo" and "mo_archive" in med:
            cols.append((med["mo_archive"] + q * med["mo_query"]) / 60)
        elif k == "ga" and "ga" in med:
            cols.append(q * med["ga"] / 60)
        elif k in ("rules", "opact") and f"{k}_archive" in med:
            cols.append((med[f"{k}_archive"] + q * look) / 60)
        else:
            cols.append(np.full(len(q), np.nan))
    write_dat("amort.dat", list(zip(q, *cols)),
              ["queries", "rl_min", "mo_min", "ga_min", "rules_min",
               "opact_min"])


def n_verify(ds):
    """Exhaustive verifications per query of the revised protocol: the
    synthesized candidates in increasing order of cost until the first that
    meets the budget (all of them for a repaired query, whose repair time
    includes its own verifications)."""
    by_q = {}
    for d in ds:
        by_q.setdefault((d["pref"], _qkey(d)), []).append(d)
    out = []
    for g in by_q.values():
        c = sorted((d for d in g if not d.get("repaired")),
                   key=lambda d: d["row"]["cost_real"])
        k = next((i + 1 for i, d in enumerate(c)
                  if d.get("exhaustive") and d["MRED"] <= d["eps"]), len(c))
        out.append(k)
    return out


# ---------------------------------------------------------------------------
# plots of the comparison
# ---------------------------------------------------------------------------

def plot_data(D, res1, res2):
    if res1 is not None:
        fam = res1["fam"]
        for name, members in (("lib", ["library"]), ("evo", ["evoapprox"]),
                              ("floor", ["floor"]), ("rules", ["rules"]),
                              ("nsga", ["nsga2-s0"]), ("rlk", ["rlk-s0"]),
                              ("opact", ["opact"]), ("rl", ["rl-s0"])):
            # OPACT's designs as generated (their variants with the other
            # families' adder have the same error and a higher ADP)
            pts = [(100 * d["MRED"], d["adp"]) for m in members
                   for d in fam.get(m, []) if d["MRED"] > 0
                   and (d.get("row") or {}).get("adder", "ks") == "ks"]
            write_dat(f"p1_{name}.dat", pts, ["mred_pct", "adp"])
        reg = res1["reg"]
        cols = []
        for name in ("library", "evoapprox", "floor", "rules", "nsga2-s0",
                     "rlk-s0", "rl-s0"):
            v = reg.get(name)
            cols.append(100 * v if v is not None else np.full(len(GRID), np.nan))
        write_dat("regret_p1.dat", [(100 * GRID[i], *[c[i] for c in cols])
                                    for i in range(len(GRID))],
                  ["eps_pct", "lib", "evo", "floor", "rules", "nsga", "rlk",
                   "rl"])
        # Fig. 5(b): best feasible ADP of the families that compete at the
        # top, relative to the cheapest design of any family (1 + regret);
        # the policies as medians over seeds, NaN where nothing is feasible
        cur, orc = res1["curves"], res1["oracle"]

        def rel(prefix):
            ks = [k for k in cur if k == prefix or k.startswith(prefix + "-")]
            c = np.median(np.vstack([cur[k] for k in ks]), axis=0)
            return np.where(np.isfinite(c), c / orc, np.nan)
        names = ("rules", "floor", "rl", "rl1", "nsga2r", "opact")
        cols = [rel(p) if any(k == p or k.startswith(p + "-") for k in cur)
                else np.full(len(GRID), np.nan) for p in names]
        write_dat("rel_p1.dat", [(100 * GRID[i], *[c[i] for c in cols])
                                 for i in range(len(GRID))],
                  ["eps_pct"] + list(names))
    if res2 is not None:
        fam = res2["fam"]
        allv = [d for k, v in fam.items()
                if not k.startswith(("rl-s1", "rl-s2", "rl1-", "rlk-", "rlt-",
                                     "nsga2-s1", "nsga2-s2", "nsga2r-s1",
                                     "nsga2r-s2"))
                for d in v]
        nd = {id(d) for d in TM.nondominated(allv, TM.ADP, "MRED15")}
        for name, members in (("lib", ["library"]), ("evo", ["evoapprox"]),
                              ("floor", ["floor"]), ("rules", ["rules"]),
                              ("nsga", ["nsga2-s0"]),
                              ("nsgar", ["nsga2r-s0"]), ("opact", ["opact"]),
                              ("rl", ["rl-s0"])):
            ds = [d for m in members for d in fam.get(m, []) if d["MRED15"] > 0
                  and (d.get("row") or {}).get("adder", "ks") == "ks"]
            write_dat(f"p2_{name}.dat", [(100 * d["MRED15"], d["adp"])
                                         for d in ds if id(d) not in nd],
                      ["mred_pct", "adp"])
            write_dat(f"p2_{name}_par.dat", [(100 * d["MRED15"], d["adp"])
                                             for d in ds if id(d) in nd],
                      ["mred_pct", "adp"])
        mac("ParRlPTwo", sum(1 for d in fam.get("rl-s0", []) if id(d) in nd))
        mac("ParTotPTwo", len(nd))


def composition(D, key="rl", sfx=""):
    """Cell mix of the policy's area--delay designs against the budget."""
    rows = []
    for d in sorted((d for d in D[key].get(0, []) if d["pref"] == "ADP"),
                    key=lambda d: d["eps"]):
        h = d.get("hist") or {}
        tot = sum(v for k, v in h.items() if not k.startswith("_"))
        if not tot:
            continue
        ex = sum(v for k, v in h.items() if k.startswith("EX"))
        hi = sum(v for k, v in h.items() if k.startswith("AP42-") and
                 k[5:] in ("A", "B", "Yang3", "C", "D", "Strollo2"))
        lo = sum(v for k, v in h.items() if k.startswith("AP42-")) - hi
        sm = sum(v for k, v in h.items() if k.startswith(("A3-", "A2-")))
        rows.append((100 * d["eps"], ex / tot, hi / tot, lo / tot, sm / tot,
                     tot, h.get("_dropped", 0)))
    if rows:
        write_dat(f"alloc_tcad{sfx.lower()}.dat", rows,
                  ["eps_pct", "exact", "hi42", "lo42", "small", "cells",
                   "dropped"])
        mac("CompCellsLo" + sfx, f"{rows[0][5]}")
        mac("CompCellsHi" + sfx, f"{rows[-1][5]}")
        mac("CompDropLo" + sfx, f"{rows[0][6]}")
        mac("CompDropHi" + sfx, f"{rows[-1][6]}")
        mac("CompExactLo" + sfx, f(100 * rows[0][1], 0))
        mac("CompExactHi" + sfx, f(100 * rows[-1][1], 0))
    # distinct approximate cell types per design, and how many designs of
    # the three seeds carry no compensation constant
    ds = [d for v in D[key].values() for d in v]
    types = [sum(1 for k in (d.get("hist") or {})
                 if not k.startswith(("_", "EX"))) for d in ds]
    if types:
        mac("CompTypesMed" + sfx, f(float(np.median(types)), 0))
        mac("CompKZero" + sfx, sum(1 for d in ds if not d.get("K")))
        mac("CompKN" + sfx, len(ds))


# ---------------------------------------------------------------------------
# ablations, mask slack, independent PPO, other widths, applications
# ---------------------------------------------------------------------------

def abl_designs(name, seed=0, ddir=None):
    """(designs with exhaustive metrics, queries), or (None, 0) while the
    run or its exhaustive evaluation is missing.  A query whose samples all
    violated the budget returns no design and counts as infeasible."""
    path = os.path.join(TD.TC, "abl", name + ".json")
    ddir = ddir or os.path.join(HERE, "runs", "tcad", "abl", name, "designs")
    raw = TD._load(path)
    if raw is None:
        return None, 0
    rows = raw["rows"] if isinstance(raw, dict) else raw
    nd = sum(1 for r in rows if r.get("netlist"))
    ds = [d for d in TD.rows_designs(path, ddir, name, seed)
          if d.get("exhaustive")]
    if len(ds) < nd:
        return None, 0
    return ds, len(rows)


def _qkey(d):
    return f"{d['eps']:.6e}"


def abl_stats(ds, nq, ref, y_ref):
    """(feasible, queries, ADP of the variant over the reference on the
    budgets both meet (geometric mean), hypervolume over the reference's)."""
    fv = {_qkey(d): d["adp"] for d in ds if d["MRED"] <= d["eps"]}
    fr = {_qkey(d): d["adp"] for d in ref if d["MRED"] <= d["eps"]}
    common = sorted(set(fv) & set(fr))
    logs = [np.log(fv[k] / fr[k]) for k in common]
    ratio = float(np.exp(np.mean(logs))) if common else np.nan
    h_ref = TM.hypervolume(ref, TM.ADP, y_ref)
    hv = TM.hypervolume(ds, TM.ADP, y_ref) / h_ref if h_ref > 0 else np.nan
    return len(fv), nq, ratio, hv, logs


def _abl_rows(variants, ref, y_ref, sfx):
    """Rows (label, feasible, queries, ADP ratio, HV ratio) of an ablation
    table; variants: (run name with {} for the seed, label, macro tag)."""
    rows = []
    for fmt, label, tag in variants:
        st = []
        for s in SEEDS:
            ds, nq = abl_designs(fmt.format(s), s)
            if ds is None or ref[s][0] is None:
                continue                        # not evaluated exhaustively yet
            st.append(abl_stats(ds, nq, ref[s][0], y_ref))
        if not st:
            continue
        feas, nq = sum(x[0] for x in st), sum(x[1] for x in st)
        r = float(np.nanmedian([x[2] for x in st]))
        h = float(np.nanmedian([x[3] for x in st]))
        # paired test over the queries both answer, the seeds pooled
        logs = np.array([v for x in st for v in x[4]])
        p = pval(np.exp(logs), np.ones_like(logs)) if tag != "Ref" else "---"
        mac(f"Abl{tag}Feas{sfx}", f"{feas}/{nq}")
        mac(f"Abl{tag}Adp{sfx}", f(100 * (r - 1), 1))
        mac(f"Abl{tag}Hv{sfx}", f(100 * h, 0))
        mac(f"Abl{tag}P{sfx}", ptext(p))
        rows.append((label, feas, nq, r, h, tag == "Ref", p))
    return rows


def _abl_tex(rows):
    out = []
    for label, feas, nq, r, h, is_ref, p in rows:
        d = ("---" if is_ref or not np.isfinite(r)
             else f"${round(100 * (r - 1), 1) + 0.0:+.1f}$")
        out.append(f"{label} & {feas}/{nq} & {d} & {p} & --- \\\\")
    return out


ABL_COMMON = (("no-cond", "Unconditioned policy", "NoCond"),
              ("concat", "Query concatenated, no FiLM", "Concat"),
              ("lam1", "Fixed $\\lambda{=}1$", "LamOne"),
              ("lam4", "Fixed $\\lambda{=}4$", "LamFour"),
              ("no-42", "No $4$:$2$ cells", "NoFourTwo"),
              ("no-drop", "No bit dropping", "NoDrop"),
              ("no-calib", "Uncalibrated tier 2", "NoCalib"))


def ablation(D):
    y_ref = D["exact"]["dadda"]["adp"]
    # three sets: the final configuration (simulated mask, slack 0.8), the
    # simulated mask at slack 1.0, and the kappa-proxy mask of the conference
    # version.  The kappa-proxy and unmasked rows come from the kappa runs
    # (no mask is the same in all three).
    SETS = (("abl08", "", "ind08"), ("sabl", "S", "sindep"),
            ("abl", "K", "indep"))
    for prefix, sfx, ind in SETS:
        ref = {s: abl_designs(f"{prefix}-ref-s{s}", s) for s in SEEDS}
        # the conditioning and multiplier ablations of the final
        # configuration were repeated at 5120 episodes (upper block)
        A = ablation5k(D) if prefix == "abl08" else []
        redo = {v for v, _, _ in ABL5K} if A else set()
        var = [(f"{prefix}-ref-s{{}}", "Full method", "Ref")]
        var += [(f"{prefix}-{v}-s{{}}", label, tag)
                for v, label, tag in ABL_COMMON if v not in redo]
        if prefix == "abl08":
            var += [("abl-ref-s{}", "$\\kappa$-proxy mask", "KappaMask"),
                    ("abl-no-mask-s{}", "No feasibility mask", "NoMask")]
        elif prefix == "abl":
            var += [("abl-no-mask-s{}", "No feasibility mask", "NoMask")]
        L = _abl_tex(_abl_rows(var, ref, y_ref, sfx))
        # mask slack (sigma for the kappa mask): the reference value has no row
        word = {"0.65": "ZeroSixFive", "0.8": "ZeroEight", "1.0": "One",
                "1.25": "OneQuarter", "1.5": "OneHalf", "2.0": "Two",
                "3.0": "Three"}
        sweep = {"abl08": (("0.65", "abl08-slack0.65-s{}"),
                           ("1.0", "sabl-ref-s{}"),
                           ("1.25", "sabl-slack1.25-s{}")),
                 "abl": (("1.0", "abl-sigma1.0-s{}"),
                         ("2.0", "abl-sigma2.0-s{}"),
                         ("3.0", "abl-sigma3.0-s{}"))}.get(prefix, ())
        rows = _abl_rows([(fmt, f"Mask slack $\\rho{{=}}{sig}$",
                           "Slack" + word[sig]) for sig, fmt in sweep],
                         ref, y_ref, sfx)
        S = _abl_tex(rows)
        if L:
            body = "\n".join(L) + ("\n\\midrule\n" + "\n".join(S) if S else "")
            if A:
                body = ("\\multicolumn{5}{l}{\\emph{$5120$ episodes, $32$ "
                        "budgets per preference, top-4 at $\\epsilon/\\rho$}}"
                        "\\\\\n" + "\n".join(A) + "\n\\midrule\n"
                        "\\multicolumn{5}{l}{\\emph{$900$ episodes, ten "
                        "area--delay budgets, top-1 at $\\epsilon$}}\\\\\n"
                        + body)
            write_tex(f"tab_abl{sfx.lower()}.tex",
                      TAB_ABL.replace("@@ROWS@@", body))
        # independent PPO per budget against one conditioned policy
        I = []
        gains = {"full": [], "equal": []}
        for eps in ("0.001", "0.005", "0.02", "0.1"):
            cond, _ = abl_designs(f"{ind}-cond-e{eps}-s0", 0, os.path.join(
                HERE, "runs", "tcad", "abl", f"{prefix}-ref-s0",
                f"designs_e{eps}"))
            cells, vals = [f"{100 * float(eps):g}"], {}
            for tag, name in (("cond", None),
                              ("equal", f"{ind}-equal-e{eps}-s0"),
                              ("full", f"{ind}-full-e{eps}-s0")):
                ds = cond if name is None else abl_designs(name, 0)[0]
                if not ds:
                    cells.append("---")
                    continue
                d = ds[0]
                ok = d["MRED"] <= d["eps"]
                vals[tag] = d["adp"] if ok else np.nan
                cells.append(f"{d['adp']:.0f}" + ("" if ok else "$^\\times$"))
            for tag in ("full", "equal"):
                if np.isfinite(vals.get(tag, np.nan)) and \
                        np.isfinite(vals.get("cond", np.nan)):
                    gains[tag].append(vals[tag] / vals["cond"] - 1)
            I.append(" & ".join(cells) + " \\\\")
        if any("---" not in r for r in I):
            write_tex(f"tab_indep{sfx.lower()}.tex",
                      TAB_INDEP.replace("@@ROWS@@", "\n".join(I)))
        for tag, n in (("full", "Full"), ("equal", "Equal")):
            if gains[tag]:
                mac(f"Indep{n}Adp{sfx}", f(100 * float(np.mean(gains[tag])), 1))


ABL5K = (("no-cond", "Unconditioned policy", "NoCond"),
         ("concat", "Query concatenated, no FiLM", "Concat"),
         ("lam1", "Fixed $\\lambda{=}1$", "LamOne"))


def abl5k_designs(v, s, pref):
    """Candidates of a 5120-episode ablation run (the four cheapest
    estimates per query), or of the full method's 5120-episode run cut to
    its four cheapest, with exhaustive error."""
    sfx = "" if pref == "ADP" else "_pdp"
    if v == "ref":
        ds = TD.topk_designs(seeds=(s,), run_fmt="sim08_s{}", prefs=(pref,))
        ds = [d for d in ds if (d["row"].get("rank") is not None
                                and d["row"]["rank"] < 4)]
    else:
        run = os.path.join(HERE, "runs", "tcad", "abl5k", f"{v}-s{s}")
        ds = TD.rows_designs(os.path.join(TD.TC, "abl5k", f"{v}-s{s}{sfx}.json"),
                             os.path.join(run, "designs" + sfx), v, s)
    return [d for d in ds if d.get("exhaustive")]


def ablation5k(D):
    """Rows of the conditioning and multiplier ablations at 5120 episodes
    (three seeds, 32 budgets per preference): answers that meet their
    budget, and the mean cost of the median-over-seeds curve relative to
    the full method (ADP for the area--delay queries, synthesized PDP for
    the power--delay ones), with the Wilcoxon p-value over the budgets."""
    PDP = lambda d: d["row"]["pdp"]                         # noqa: E731
    ref = {(p, s): abl5k_designs("ref", s, p) for p in ("ADP", "PDP")
           for s in SEEDS}
    if not all(ref.values()):
        return []

    def med(dsets, cost):
        return np.median(np.vstack([TM.curve(ds, cost, GRID) for ds in dsets]),
                         axis=0)

    def n_ok(dsets):
        n = 0
        for ds in dsets:
            q = {(d["pref"], _qkey(d)) for d in ds if d["MRED"] <= d["eps"]}
            n += len(q)
        return n
    c_ref = {p: med([ref[(p, s)] for s in SEEDS], c)
             for p, c in (("ADP", TM.ADP), ("PDP", PDP))}
    nq = 32 * len(SEEDS)
    rows = [f"Full method & {n_ok([ref[('ADP', s)] for s in SEEDS])}/{nq} & "
            "--- & --- & --- \\\\"]
    for v, label, tag in ABL5K:
        cells, have = [label], False
        var = {p: [abl5k_designs(v, s, p) for s in SEEDS] for p in ("ADP", "PDP")}
        if not all(var["ADP"]):
            continue
        cells.append(f"{n_ok(var['ADP'])}/{nq}")
        for p, cost in (("ADP", TM.ADP), ("PDP", PDP)):
            if not all(var[p]):
                cells += ["---"] if p == "PDP" else ["---", "---"]
                continue
            c = med(var[p], cost)
            ok = np.isfinite(c) & np.isfinite(c_ref[p])
            delta = 100 * float(np.mean(c[ok] / c_ref[p][ok] - 1))
            mac(f"AblFive{tag}D{p}", f(round(delta, 1) + 0.0, 1))
            mac(f"AblFive{tag}P{p}", ptext(pval(c[ok], c_ref[p][ok])))
            mac(f"AblFive{tag}Win{p}", int(np.sum(c[ok] < c_ref[p][ok])))
            cells.append(f"${round(delta, 1) + 0.0:+.1f}$")
            if p == "ADP":
                cells.append(pval(c[ok], c_ref[p][ok]))
            have = True
        if have:
            rows.append(" & ".join(cells) + " \\\\")
    return rows


TAB_ABL = r"""\begin{table}[t]
\caption{Ablations (three seeds, exhaustive error, no repair; $\Delta$: mean
cost relative to the full method of the same block).}
\label{tab:abl}
\centering\footnotesize
\setlength{\tabcolsep}{3pt}
\begin{tabular}{lrrrr}
\toprule
Variant & Feasible & $\Delta$ADP (\%) & $p$ & $\Delta$PDP (\%)\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""

TAB_INDEP = r"""\begin{table}[t]
\caption{One budget-conditioned policy against an independent PPO policy per
budget (seed $0$, area--delay preference, ADP in $\mu$m$^2{\cdot}$ns).
Conditioned: $900$ episodes in total for all budgets. Independent: $225$
episodes per budget ($900$ for the four) or $900$ per budget ($3600$).
$^\times$: violates $\epsilon$ on all operand pairs.}
\label{tab:indep}
\centering\footnotesize
\begin{tabular}{rrrr}
\toprule
$\epsilon$ (\%) & Conditioned & Indep.\ $225$ & Indep.\ $900$\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


def samples_study(D):
    """Cost of the returned design against the number of samples per query
    (seed 0, eight area--delay budgets), next to the cheapest rule design."""
    ks = (16, 64, 256)
    res = {}
    run_fmt, res_fmt = TD.RUNS["sim"]
    for k in ks:
        path = os.path.join(TD.TC, f"{res_fmt.format(0)}_k{k}.json")
        raw = TD._load(path)
        if raw is None:
            return
        rows = raw["rows"] if isinstance(raw, dict) else raw
        nd = sum(1 for r in rows if r.get("netlist"))
        ds = [d for d in TD.rows_designs(path, os.path.join(
            HERE, "runs", "tcad", run_fmt.format(0), f"designs_k{k}"), "rl", 0)
            if d.get("exhaustive")]
        if len(ds) < nd:
            return
        res[k] = {_qkey(d): d for d in ds}
        res[k]["_n"] = len(rows)
    rules = [d for d in D["rules"] if d.get("exhaustive")]
    budgets = sorted({float(q) for k in ks for q in res[k] if q != "_n"})
    L, gaps = [], {k: [] for k in ks}
    for e in budgets:
        q = f"{e:.6e}"
        cells = [f"{100 * e:.2g}"]
        for k in ks:
            d = res[k].get(q)
            if d is None:
                cells.append("---")
            elif d["MRED"] <= e:
                cells.append(f"{d['adp']:.0f}")
            else:
                cells.append(f"{d['adp']:.0f}$^\\times$")
        ok = [d["adp"] for d in rules if d["MRED"] <= e]
        best_rule = min(ok) if ok else np.nan
        cells.append(f"{best_rule:.0f}" if ok else "---")
        for k in ks:
            d = res[k].get(q)
            if d is not None and d["MRED"] <= e and ok:
                gaps[k].append(d["adp"] / best_rule - 1)
        L.append(" & ".join(cells) + " \\\\")
    for k, word in zip(ks, ("Sixteen", "SixtyFour", "TwoFiftySix")):
        feas = sum(1 for key, d in res[k].items()
                   if key != "_n" and d["MRED"] <= d["eps"])
        mac(f"Ks{word}Feas", f"{feas}/{res[k]['_n']}")
        if gaps[k]:                     # signed: above (+) or below the rules
            mac(f"Ks{word}VsRules", f"${100 * float(np.mean(gaps[k])):+.1f}$")
    write_tex("tab_ks.tex", TAB_KS.replace("@@ROWS@@", "\n".join(L)))


TAB_KS = r"""\begin{table}[t]
\caption{ADP of the design returned for a query against the number of samples
$K_\mathrm{s}$ (seed $0$, area--delay preference, no repair), and the
cheapest rule design. $^\times$: violates $\epsilon$ on all operand pairs.}
\label{tab:ks}
\centering\footnotesize
\begin{tabular}{rrrrr}
\toprule
$\epsilon$ (\%) & $K_\mathrm{s}{=}16$ & $64$ & $256$ & Rules\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


def half_training(D):
    """The checkpoint after half the episodes against the final policy, on
    the 16 area--delay queries of the checkpoint (best feasible ADP)."""
    ratios, feas, nq = [], 0, 0
    run_fmt, res_fmt = TD.RUNS["sim"]
    for s in SEEDS:
        path = os.path.join(TD.TC, f"{res_fmt.format(s)}_ep2560.json")
        raw = TD._load(path)
        if raw is None:
            continue
        rows = raw["rows"] if isinstance(raw, dict) else raw
        ds = [d for d in TD.rows_designs(path, os.path.join(
            HERE, "runs", "tcad", run_fmt.format(s), "designs_ep2560"),
            "rl-half", s) if d.get("exhaustive")]
        if len(ds) < len(rows):
            continue
        full = [d for d in D["rl1"][s] if d["pref"] == "ADP"]
        grid = np.array(sorted({d["eps"] for d in ds}))
        a, b = TM.curve(ds, TM.ADP, grid), TM.curve(full, TM.ADP, grid)
        ok = np.isfinite(a) & np.isfinite(b)
        ratios.append(float(np.exp(np.mean(np.log(a[ok] / b[ok])))))
        feas += sum(1 for d in ds if d["MRED"] <= d["eps"])
        nq += len(rows)
    if ratios:
        mac("HalfAdp", f(100 * (float(np.median(ratios)) - 1), 1))
        mac("HalfAdpLo", f(100 * (min(ratios) - 1), 1))
        mac("HalfAdpHi", f(100 * (max(ratios) - 1), 1))
        mac("HalfFeas", f"{feas}/{nq}")


WIDTH_KINDS = (("scratch", "gen{n}s08-s{s}", "Scratch", "Scratch"),
               ("zs", "gen{n}zs-s{s}", "Zero-shot", "ZeroShot"),
               ("ft", "gen{n}ft-s{s}", "Fine-tuned", "FineTune"))


def widths():
    """Operand-width transfer (revised protocol, three seeds): policies
    trained at the width from scratch, the 16-bit policies used as they are,
    and the 16-bit policies fine-tuned at the width, against the floor and
    the rule family built at the same width (median curve over the seeds,
    16 area--delay budgets)."""
    L = []
    for n, word in ((8, "Eight"), (12, "Twelve")):
        fl = TD._load(os.path.join(TD.TC, f"floor_n{n}.json"), [])
        ru = [d for d in TD.search_designs(f"rules_n{n}", "rules")
              if d.get("exhaustive")]
        meta = TD._load(os.path.join(TD.TC, f"rules_n{n}.json"), {}).get("meta")
        if not fl or not ru:
            continue
        exact = next(r["adp"] for r in fl if r["kind"] == "dadda"
                     and r["trunc"] == 0)
        mac(f"Gen{word}ExactADP", f(exact, 0))
        if meta:
            mac(f"Gen{word}RulesMin", f(meta["seconds"] / 60, 0))
            mac(f"Gen{word}RulesNgrid", meta["n_grid"])
        first = True
        for kind, fmt, label, tag in WIDTH_KINDS:
            curves, feas, nq, tmin, eps_ = [], 0, 0, [], None
            for s in SEEDS:
                run = fmt.format(n=n, s=s)
                path = os.path.join(TD.TC, f"{run}_m125k8.json")
                raw = TD._load(path)
                if raw is None:
                    break
                ds = [d for d in TD.rows_designs(path, os.path.join(
                    HERE, "runs", "tcad", run, "designs_m125k8"),
                    f"gen{n}", s) if d.get("exhaustive")]
                if len(ds) < sum(1 for r in raw if r.get("netlist")):
                    break                       # exhaustive pass not done
                grid = np.array(sorted({r["eps"] for r in raw}))
                eps_ = grid if eps_ is None else eps_
                curves.append(TM.curve(ds, TM.ADP, eps_))
                qs = {_qkey(d) for d in ds if d["MRED"] <= d["eps"]}
                feas += len(qs)
                nq += len(grid)
                lg = TD._load(os.path.join(HERE, "runs", "tcad", run,
                                           "log.json"))
                tmin.append(lg["log"][-1]["t"] / 60 if lg and lg["log"]
                            else 0.0)
            if len(curves) < len(SEEDS):
                continue
            c_rl = np.median(np.vstack(curves), axis=0)
            cells = []
            for name, fam in (("Floor", fl), ("Rules", ru)):
                c = TM.curve(fam, TM.ADP, eps_)
                ok = np.isfinite(c_rl) & np.isfinite(c)
                win = int(np.sum(c_rl[ok] < c[ok] * (1 - 5e-3)))
                lose = int(np.sum(c_rl[ok] > c[ok] * (1 + 5e-3)))
                gain = float(np.mean(1 - c_rl[ok] / c[ok])) if ok.any() else np.nan
                mac(f"Gen{word}{tag}Win{name}", win)
                mac(f"Gen{word}{tag}Lose{name}", lose)
                mac(f"Gen{word}{tag}Gain{name}", f(round(100 * gain, 1) + 0.0, 1))
                mac(f"Gen{word}{tag}P{name}", ptext(pval(c_rl[ok], c[ok])))
                cells += [f"{win}/{int(ok.sum()) - win - lose}/{lose}",
                          f"${round(100 * gain, 1) + 0.0:+.1f}$"]
            t = float(np.median(tmin))
            mac(f"Gen{word}{tag}Feas", f"{feas}/{nq}")
            mac(f"Gen{word}{tag}Train", f(t, 0))
            head = f"\\multirow{{3}}{{*}}{{${n}\\times{n}$}}" if first else ""
            first = False
            L.append(f"{head} & {label} & {feas}/{nq} & " + " & ".join(cells)
                     + f" & {t:.0f} \\\\")
        if L and n in (8, 12):
            L.append("\\midrule")
    L += asap7_rows()
    if L:
        if L[-1] == "\\midrule":
            L.pop()
        write_tex("tab_width.tex", TAB_WIDTH.replace("@@ROWS@@", "\n".join(L)))


A7 = os.path.join(TD.TC, "asap7")
A7_KINDS = (("carry", "Carried over", "Carry"),
            ("zs", "Zero-shot", "ZeroShot"),
            ("ft", "Fine-tuned", "FineTune"),
            ("sc", "Scratch", "Scratch"))


def _wtl(c_rl, c):
    ok = np.isfinite(c_rl) & np.isfinite(c)
    win = int(np.sum(c_rl[ok] < c[ok] * (1 - 5e-3)))
    lose = int(np.sum(c_rl[ok] > c[ok] * (1 + 5e-3)))
    gain = float(np.mean(1 - c_rl[ok] / c[ok])) if ok.any() else np.nan
    return ok, win, lose, gain


def asap7_rows():
    """Technology transfer (16 bits, ASAP7 RVT TT): the per-budget Nangate45
    designs of the policies synthesized in ASAP7 ("carried over"), the
    continued policies used as they are and fine-tuned in ASAP7, and policies
    trained there from scratch with the fine-tuning episodes, against the
    floor and the rule family synthesized (and, for the rules, screened and
    selected) in ASAP7; median curve over three seeds, 16 area--delay
    budgets."""
    fl = [d for d in TD.rows_designs(os.path.join(A7, "floor.json"),
                                     os.path.join(A7, "floor_designs"),
                                     "floor") if d.get("exhaustive")]
    ru = [d for d in TD.rows_designs(os.path.join(A7, "rules.json"),
                                     os.path.join(A7, "rules_designs"),
                                     "rules") if d.get("exhaustive")]
    if not fl or not ru:
        return []
    exact = next(d["adp"] for d in fl if d["row"]["kind"] == "dadda"
                 and d["row"]["trunc"] == 0)
    mac("TechExactADP", f(exact, 1))
    meta = TD._load(os.path.join(A7, "rules.json"), {}).get("meta")
    if meta:
        mac("TechRulesMin", f(meta["seconds"] / 60, 0))
        mac("TechRulesNgrid", meta["n_grid"])
        mac("TechRulesNsynth", len(ru))
    tr = [d for d in TD.rows_designs(os.path.join(A7, "transfer.json"),
                                     os.path.join(A7, "transfer_designs"),
                                     "transfer") if d.get("exhaustive")]
    if tr:
        from scipy.stats import spearmanr
        mac("TechSpearman", f(spearmanr([d["row"]["adp_nangate45"] for d in tr],
                                        [d["adp"] for d in tr])[0], 2))
    eps_ = None
    for kind, _, _ in A7_KINDS[1:]:
        raw = TD._load(os.path.join(A7, f"{kind}-s0_m125k8.json"))
        if raw:
            eps_ = np.array(sorted({r["eps"] for r in raw}))
            break
    if eps_ is None:
        return []
    L = []
    for kind, label, tag in A7_KINDS:
        curves, feas, nq, tmin = [], 0, 0, []
        for s in SEEDS:
            if kind == "carry":
                ds = [d for d in tr if d["row"]["family"] == f"rl-s{s}"]
                if not ds:
                    break
                curves.append(TM.curve(ds, TM.ADP, eps_))
                continue
            path = os.path.join(A7, f"{kind}-s{s}_m125k8.json")
            raw = TD._load(path)
            if raw is None:
                break
            run = os.path.join(HERE, "runs", "tcad", "asap7", f"{kind}-s{s}")
            ds = [d for d in TD.rows_designs(path, os.path.join(
                run, "designs_m125k8"), "asap7", s) if d.get("exhaustive")]
            if len(ds) < sum(1 for r in raw if r.get("netlist")):
                break                           # exhaustive pass not done
            grid = np.array(sorted({r["eps"] for r in raw}))
            curves.append(TM.curve(ds, TM.ADP, eps_))
            feas += len({_qkey(d) for d in ds if d["MRED"] <= d["eps"]})
            nq += len(grid)
            lg = TD._load(os.path.join(run, "log.json"))
            tmin.append(lg["log"][-1]["t"] / 60 if lg and lg["log"] else 0.0)
        if len(curves) < len(SEEDS):
            continue
        c_rl = np.median(np.vstack(curves), axis=0)
        cells = []
        for name, fam in (("Floor", fl), ("Rules", ru)):
            ok, win, lose, gain = _wtl(c_rl, TM.curve(fam, TM.ADP, eps_))
            mac(f"Tech{tag}Win{name}", win)
            mac(f"Tech{tag}Lose{name}", lose)
            mac(f"Tech{tag}Gain{name}", f(round(100 * gain, 1) + 0.0, 1))
            mac(f"Tech{tag}Excess{name}", f(round(-100 * gain, 1) + 0.0, 1))
            mac(f"Tech{tag}P{name}",
                ptext(pval(c_rl[ok], TM.curve(fam, TM.ADP, eps_)[ok])))
            cells += [f"{win}/{int(ok.sum()) - win - lose}/{lose}",
                      f"${round(100 * gain, 1) + 0.0:+.1f}$"]
        if kind == "carry":
            fe, t = "---", "---"
        else:
            fe, t = f"{feas}/{nq}", f"{float(np.median(tmin)):.0f}"
            mac(f"Tech{tag}Feas", fe)
            mac(f"Tech{tag}Train", t)
        head = "\\multirow{@@MR@@}{*}{ASAP7}" if not L else ""
        L.append(f"{head} & {label} & {fe} & " + " & ".join(cells)
                 + f" & {t} \\\\")
    if L:
        L[0] = L[0].replace("@@MR@@", str(len(L)))
    # the rule designs selected in Nangate45, carried over, against the rule
    # family selected in ASAP7
    rc = [d for d in tr if d["row"]["family"] == "rules"]
    if rc and eps_ is not None:
        ok, win, lose, gain = _wtl(TM.curve(rc, TM.ADP, eps_),
                                   TM.curve(ru, TM.ADP, eps_))
        mac("TechCarryRulesGain", f(round(100 * gain, 1) + 0.0, 1))
        mac("TechCarryRulesExcess", f(round(-100 * gain, 1) + 0.0, 1))
        mac("TechCarryRulesWin", win)
    # how the library changes the relative cost of the cells: the exact 4:2
    # cell's delay in full-adder delays (Nangate45: ExFourDelayx)
    ch = TD._load(os.path.join(A7, "cell_char_asap7.json"))
    if ch:
        mac("TechExFourDelayx", f(ch["EX4:2"]["delay"] / ch["EX3:2"]["delay"], 1))
        mac("TechExFourAreax", f(ch["EX4:2"]["area"] / ch["EX3:2"]["area"], 1))
    lg = TD._load(os.path.join(HERE, "runs", "tcad", "asap7", "ft-s0",
                               "log.json"))
    if lg:
        mac("TechFineTuneNsynth", lg["nsynth"])
    return L


TAB_WIDTH = r"""\begin{table}[t]
\caption{Other widths and the ASAP7 library ($16\times16$): three seeds,
$16$ area--delay budgets.}
\label{tab:width}
\centering\footnotesize
\setlength{\tabcolsep}{2.2pt}
\begin{tabular}{llrrrrrr}
\toprule
 & & & \multicolumn{2}{c}{vs.\ floor \cite{ref:dadda,ref:wallace}} &
\multicolumn{2}{c}{vs.\ rules \cite{ref:momeni,ref:strollo}} & Train\\
Target & Policy & Feasible & W/T/L & Gain (\%) & W/T/L & Gain (\%) & (min)\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


def applications(D):
    """Image-kernel quality against cost (blend and 5x5 Gaussian blur)."""
    apps = TD._load(os.path.join(TD.TC, "apps_tcad.json"), {})
    if not apps:
        return
    fams = (("lib", [d for d in D["lib"] if d.get("ok")]), ("evo", D["evo"]),
            ("floor", D["floor"]),
            ("rl", [d for v in D["rl"].values() for d in v]),
            ("rlk", [d for v in D["rlk"].values() for d in v]),
            ("rules", D["rules"]))
    best = {}
    for name, ds in fams:
        pts = []
        for d in ds:
            a = apps.get(d["key"])
            if not a or not d.get("exhaustive"):
                continue
            pts.append((d["adp"], d.get("e_op", np.nan),
                        min(a["blur_psnr"], 99.0), min(a["blend_psnr"], 99.0),
                        100 * a["blur_bias"], 100 * d["MRED"]))
        write_dat(f"apps_{name}.dat", pts,
                  ["adp", "eop", "blur_psnr", "blend_psnr", "blur_bias_pct",
                   "mred_pct"])
        for target in (40, 45, 50):
            c = [p[0] for p in pts if p[2] >= target]
            best[(name, target)] = min(c) if c else np.nan
        # cheapest baseline design reaching 30 dB, and its MRED
        if name not in ("rl", "rlk"):
            best.setdefault("c30", []).extend(
                (p[0], p[5]) for p in pts if p[2] >= 30)
    if best.get("c30"):
        adp30, mred30 = min(best["c30"])
        mac("AppThirtyAdp", f(adp30, 0))
        mac("AppThirtyMred", f(mred30, 0))
    # the policy's lowest blur PSNR within its budget range
    rl_psnr = [min(a["blur_psnr"], 99.0) for d in fams[3][1]
               for a in [apps.get(d["key"])] if a and d.get("exhaustive")]
    if rl_psnr:
        mac("AppRlPsnrMin", f(min(rl_psnr), 1))
    # mean relative error of the products the blur issues (its bias), for the
    # policy's designs and for the rule designs with a compensation constant
    for name, ds in (("Rl", fams[3][1]),
                     ("Rules", [d for d in D["rules"] if d.get("K")])):
        b = [abs(a["blur_bias"]) for d in ds for a in [apps.get(d["key"])] if a]
        if b:
            mac(f"AppBias{name}", f(100 * float(np.median(b)), 2))
    for target, word in ((40, "Forty"), (45, "FortyFive"), (50, "Fifty")):
        rl = best.get(("rl", target), np.nan)
        other = np.nanmin([best.get((k, target), np.nan)
                           for k in ("lib", "evo", "floor", "rules")])
        mac(f"AppRl{word}", f(rl, 0))
        mac(f"AppBase{word}", f(other, 0))
        if np.isfinite(rl) and np.isfinite(other):
            mac(f"AppGain{word}", f(100 * (1 - rl / other), 1))


def fpga():
    """The blur of Section VI-F as an FPGA engine with the multiplier of each
    design of Table V (fpga/): Fmax of the whole engine (run_blur_ooc.py),
    its outputs on the board checked against the simulation (board_blur.py),
    the figure of blur outputs, and the power over time of one engine and of
    the blur in software (trace(), board_trace.py)."""
    R = os.path.join(TD.TC, "fpga")
    sel = TD._load(os.path.join(R, "designs.json"))
    bo = TD._load(os.path.join(R, "blur_ooc.json"))
    if not sel or not bo:
        return
    E = bo["designs"]
    # the text says that the engines use no DSP block
    assert all(e["dsps"] == 0 for e in E.values()), "an engine uses DSPs"
    mac("FpgaBufgMHz", f(1e3 / bo["bufg_min_ns"], 0))
    board, clocks, nbits = {}, set(), 0
    for path in sorted(glob.glob(os.path.join(R, "blur_board", "b*",
                                              "board_blur_results.json"))):
        r = TD._load(path)
        nbits += 1
        clocks.add(round(r["pl_clock_mhz"], 1))
        board.update(r["designs"])
    def engine(r):
        """The engine of a table entry (OPACT: of the adder it was built
        with, run_blur_ooc.engines)."""
        return next(i for i in [r["id"], r.get("alt")] if i in E)

    cols = BUDGET_COLS
    grid = {(r["eps"], r["col"]): engine(r) for r in sel["rows"] if r["id"]}
    budgets = sorted({r["eps"] for r in sel["rows"]})
    # the table and the comparisons of the text leave out the loosest
    # budget, where the block RAM caps several engines at the same
    # frequency (the user, 2026-12-15); the figures still use its designs
    omit = budgets.pop()
    capped = [c for c, _ in cols if (omit, c) in grid
              and E[grid[(omit, c)]]["wpws"] < E[grid[(omit, c)]]["wns"]]
    mac("FpgaOmitEps", f"{100 * omit:.2g}")
    mac("FpgaOmitBram", len(capped))
    # one column of the page: a row per family, a column per budget, the
    # fastest engine of each budget in bold
    fm = {k: round(E[i]["fmax"], 2) for k, i in grid.items()}
    rows = []
    for c, name in cols:
        cite = f"~\\cite{{{BUDGET_REFS[c]}}}" if c in BUDGET_REFS else ""
        cells = [name + cite]
        for e in budgets:
            if (e, c) not in fm:
                cells.append("---")
                continue
            top = max(v for (b_, _), v in fm.items() if b_ == e)
            s_ = f"{fm[(e, c)]:.2f}"
            cells.append(f"\\textbf{{{s_}}}" if fm[(e, c)] == top else s_)
        rows.append(" & ".join(cells) + " \\\\")
    write_tex("tab_fpga.tex", TAB_FPGA
              .replace("@@NB@@", str(len(budgets)))
              .replace("@@NB1@@", str(len(budgets) + 1))
              .replace("@@HEAD@@", " & ".join(f"{100 * e:.2g}"
                                              for e in budgets))
              .replace("@@ROWS@@", "\n".join(rows))
              .replace("@@COLS@@", "l" + "r" * len(budgets)))
    # the policy against the other families, budget by budget
    others = [c for c, _ in cols if c != "rl"]
    comp = [("Fmax", lambda i: E[i]["fmax"], False)]
    for tag, val, lower in comp:
        win = 0
        for e in budgets:
            if (e, "rl") in grid:
                o = [val(grid[(e, c)]) for c in others if (e, c) in grid]
                me = val(grid[(e, "rl")])
                win += int(me < min(o)) if lower else int(me > max(o))
        mac(f"FpgaWin{tag}", win)
        for c in others:
            pairs = [(val(grid[(e, "rl")]), val(grid[(e, c)])) for e in budgets
                     if (e, "rl") in grid and (e, c) in grid]
            mac(f"FpgaVs{TAB_FPGA_TAGS[c]}{tag}",
                sum((a < b) if lower else (a > b) for a, b in pairs))
            gain = 100 * float(np.mean([1 - a / b if lower else a / b - 1
                                        for a, b in pairs]))
            mac(f"FpgaVs{TAB_FPGA_TAGS[c]}{tag}Gain", f(gain, 1))
            mac(f"FpgaVs{TAB_FPGA_TAGS[c]}{tag}Excess", f(-gain, 1))
    far = ("library", "evoapprox", "floor", "ga", "opact", "nsga2")
    fmax = {k: E[i]["fmax"] for k, i in grid.items()}
    mac("FpgaVsFarMinFmax", min(
        sum(fmax[(e, "rl")] > fmax[(e, c)] for e in budgets
            if (e, "rl") in fmax and (e, c) in fmax) for c in far))
    # the text says that the policy's engine is faster than the rules' and
    # the seeded NSGA-II's on average
    for c in ("rules", "nsga2r"):
        assert np.mean([fmax[(e, "rl")] / fmax[(e, c)] - 1 for e in budgets
                        if (e, "rl") in fmax and (e, c) in fmax]) > 0, c
    mac("FpgaNbudget", len(budgets))
    mac("FpgaNdesigns", len(set(grid.values())))
    mac("FpgaNimpl", len(E))
    brams = {E[i]["brams"] for i in E}
    assert len(brams) == 1, "engines differ in block RAM"
    mac("FpgaEngBram", brams.pop())
    mac("FpgaEngMet", sum(E[i]["met"] for i in E))
    # the block RAM bounds the fastest engines: its minimum period is the
    # smallest T - WPWS, and the engines limited by it reach exactly that
    bram_ns = min(E[i]["T"] - E[i]["wpws"] for i in E)
    mac("FpgaBramMHz", f(1e3 / bram_ns, 0))
    mac("FpgaNbramLimited", sum(E[i]["wpws"] < E[i]["wns"] for i in E))
    # exact references
    for r in sel["refs"]:
        tag = "Dadda" if "Dadda" in r["name"] else "Vivado"
        mac(f"Fpga{tag}Fmax", f(E[r["id"]]["fmax"], 0))
    viv = next(r["id"] for r in sel["refs"] if "Vivado" in r["name"])
    mine = [grid[(e, "rl")] for e in budgets if (e, "rl") in grid]
    fast = [100 * (E[i]["fmax"] / E[viv]["fmax"] - 1) for i in mine]
    mac("FpgaRlFmaxOverVivadoLo", f(min(fast), 0))
    mac("FpgaRlFmaxOverVivadoHi", f(max(fast), 0))
    if not board:
        return
    # the board: every engine reproduces the simulation (the text says so)
    assert set(board) >= set(E), "engines missing on the board"
    assert all(r["match"] and r["q_ok"] for r in board.values()), \
        "board results differ from the simulation"
    assert len(clocks) == 1, "bitstreams at different clocks"
    clk = clocks.pop()
    mac("FpgaBoardMHz", f(clk, 1))
    mac("FpgaBoardBits", nbits)
    mac("FpgaBoardN", len(board))
    ms = float(np.median([r["ms"] for r in board.values()]))
    mac("FpgaBlurMs", f(ms, 2))
    first = TD._load(glob.glob(os.path.join(R, "blur_board", "b*",
                                            "board_blur_results.json"))[0])
    mac("FpgaNsPerPixel", f(1e6 * ms / first["words"], 2))
    mac("FpgaClockNs", f(1e3 / clk, 2))
    trace(R, grid, clk)
    blur_figure(R, grid, board)


# the outputs shown in Fig. (fig:blur): the loosest budget of the table,
# where the differences are visible, for these families
BLUR_FIG = (("rl", "Approx-BR"), ("rules", "Rules"), ("floor", "Floor"),
            ("nsga2r", "Seeded NSGA-II"), ("evoapprox", "EvoApproxLib"),
            ("opact", "OPACT"), ("nsga2", "NSGA-II"))
BLUR_CROP = (slice(70, 310), slice(156, 396))      # cup and spoon, 240 x 240


def blur_figure(R, grid, board):
    import apps
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    imgs = {}
    for path in glob.glob(os.path.join(R, "blur_board", "b*",
                                       "blur_images.npz")):
        with np.load(path) as z:
            imgs.update({k: z[k] for k in z.files})
    X = apps.load_tcad_image()
    ref = np.clip(apps.smooth16(apps.exact_mul, X), 0, 255).astype(np.uint8)
    e = max(e for e, _ in grid)
    panels = [("exact", "Exact", ref, None)]
    for c, name in BLUR_FIG:
        i = grid[(e, c)]
        panels.append((c, name, imgs[i], board[i]["psnr"]))
    cells = []
    for k, (c, name, img, p) in enumerate(panels):
        fn = f"blur_{k}.png"
        plt.imsave(os.path.join(OUT, fn), img[BLUR_CROP], cmap="gray",
                   vmin=0, vmax=255)
        sub = f"({chr(97 + k)}) {name}" + (
            "\\\\[-0.3mm]\\phantom{(a)} " + f"{p:.1f}\\,dB" if p else
            "\\\\[-0.3mm]\\phantom{(a)} reference")
        cells.append("\\begin{minipage}[t]{0.243\\columnwidth}\\centering"
                     f"\\includegraphics[width=\\linewidth]{{tcad/data/{fn}}}"
                     f"\\\\[-0.4mm]{{\\scriptsize {sub}}}\\end{{minipage}}")
    body = ("%\n".join(cells[:4]) + "\\\\[1mm]\n" + "%\n".join(cells[4:]))
    write_tex("fig_blur.tex", FIG_BLUR.replace("@@BODY@@", body).replace(
        "@@EPS@@", f"{100 * e:g}"))


FIG_BLUR = r"""\begin{figure}[t]
\centering
@@BODY@@
\caption{Blur of a detail of the test image on the board, with the
multiplier each family returns at the @@EPS@@\% budget, and the PSNR of
the whole image.}
\label{fig:blur}
\end{figure}
"""


# the pass of board_trace.py that Fig. (fig:trace) shows (in the other,
# background activity adds small blips to the sleeps of both runs shown),
# and the width of the bins of the trace
TRACE_PASS = 0
TRACE_BIN_S = 0.01


def trace(R, grid, clk):
    """The power of the board's core rail over time while one A53 core and
    the engine of the policy's design at the loosest budget blur the test
    image (board_trace.py): Fig. (fig:trace), and the numbers of the text,
    means of the passes."""
    paths = glob.glob(os.path.join(R, "blur_board", "b*",
                                   "board_trace_results.json"))
    if not paths:
        return
    assert len(paths) == 1, "more than one trace"
    res = TD._load(paths[0])
    Z = np.load(paths[0].replace("_results.json", "_samples.npz"))
    assert res["design"] == grid[(max(e for e, _ in grid), "rl")]
    assert round(res["pl_clock_mhz"], 1) == clk
    runs = res["runs"]
    assert all(r["match_first"] and r["match_last"] for r in runs)

    def m(kind, key):
        return float(np.mean([r[key] for r in runs if r["kind"] == kind]))

    sw = ("a53", "a53x4", "a53_plslow")
    # the text: while it runs, the engine draws more than one A53 core, but
    # it is faster and needs less energy than every software run
    assert m("engine", "power_w") > m("a53", "power_w")
    assert all(m("engine", "s") < m(k, "s")
               and m("engine", "energy_j") < m(k, "energy_j") for k in sw)
    mac("FpgaTraceImages", res["images"])
    mac("FpgaTraceSleep", f"{res['sleep_s']:g}")
    mac("FpgaTraceRuns", res["passes"])
    mac("FpgaTraceGHz", f(res["a53_mhz"] / 1e3, 1))
    mac("FpgaTraceGcc", re.search(r"(\d+\.\d+)\.\d+$", res["gcc"]).group(1))
    mac("FpgaTraceSlowMHz", f(res["slow_mhz"], 0))
    mac("FpgaPmbusRate", f"{round(res['samples_per_s'], -2):.0f}")
    for kind, tag in (("engine", "Eng"), ("a53", "A"), ("a53x4", "Afour"),
                      ("a53_plslow", "Slow")):
        mac(f"FpgaTrace{tag}S", f(m(kind, "s"), 3))
        mac(f"FpgaTrace{tag}W", f(m(kind, "power_w"), 2))
        mac(f"FpgaTrace{tag}J", f"{m(kind, 'energy_j'):#.3g}")
        if kind != "engine":
            mac(f"FpgaTrace{tag}Time", f(m(kind, "s") / m("engine", "s"), 1))
            mac(f"FpgaTrace{tag}Energy",
                f(m(kind, "energy_j") / m("engine", "energy_j"), 1))
    mac("FpgaTraceSleepW", f(float(np.mean(
        [r["sleep_w"] for r in runs if r["kind"] != "a53_plslow"])), 2))
    mac("FpgaTraceSlowSleepW", f(m("a53_plslow", "sleep_w"), 2))
    # the passes of a kind differ by at most this much in energy (%)
    mac("FpgaTraceRepro", f(100 * max(
        np.ptp([r["energy_j"] for r in runs if r["kind"] == k])
        / m(k, "energy_j") for k in ("engine",) + sw), 0))
    # the figure: the power in bins from the start of the first sleep
    t, pw = Z["t"], Z["v_mv"] * Z["i_ma"] / 1e6
    shown = {}
    for (t0, t1, t2, t3), kind, ps in zip(Z["spans"], Z["span_kind"],
                                          Z["span_pass"]):
        if ps != TRACE_PASS or kind not in ("a53", "engine"):
            continue
        w = (t >= t0) & (t < t3)
        b = ((t[w] - t0) // TRACE_BIN_S).astype(int)
        n = np.bincount(b)
        mu = np.bincount(b, pw[w]) / np.maximum(n, 1)
        k = np.nonzero(n)[0]
        write_dat(f"trace_{kind}.dat",
                  [((i + 0.5) * TRACE_BIN_S, float(mu[i])) for i in k],
                  ["t", "p"])
        r = next(x for x in runs if x["kind"] == kind and x["pass_"] == ps)
        mid = (k + 0.5) * TRACE_BIN_S
        shown[str(kind)] = dict(a=t1 - t0, b=t2 - t0, end=t3 - t0,
                                lo=float(mu[k].min()), hi=float(mu[k].max()),
                                idle=float(np.median(mu[k][mid < t1 - t0])),
                                s=r["s"], j=r["energy_j"])
    A, E_ = shown["a53"], shown["engine"]
    xmax = np.ceil(max(A["end"], E_["end"]) * 10) / 10
    ymin = np.floor((min(A["lo"], E_["lo"]) - 0.02) * 20) / 20
    # the arrows over the runs, their labels above or beside them, and the
    # labels of the sleeps just above the idle power
    yarr = max(A["hi"], E_["hi"]) + 0.04
    ymax = np.ceil((yarr + 0.13) * 20) / 20
    ysl = float(np.median([A["idle"], E_["idle"]])) + 0.012
    body = (FIG_TRACE.replace("@@XMAX@@", f"{xmax:g}")
            .replace("@@YMIN@@", f"{ymin:g}").replace("@@YMAX@@", f"{ymax:g}")
            .replace("@@YARR@@", f"{yarr:.3f}").replace("@@YSL@@", f"{ysl:.3f}")
            .replace("@@N@@", str(res["images"]))
            .replace("@@TX@@", f(A["s"] / E_["s"], 1))
            .replace("@@EX@@", f(A["j"] / E_["j"], 1)))
    for v, tag in ((A, "A"), (E_, "E")):
        body = (body.replace(f"@@{tag}1@@", f"{v['a']:.4f}")
                .replace(f"@@{tag}2@@", f"{v['b']:.4f}")
                .replace(f"@@{tag}MID@@", f"{(v['a'] + v['b']) / 2:.4f}")
                .replace(f"@@{tag}SL1@@", f"{v['a'] / 2:.4f}")
                .replace(f"@@{tag}SL2@@", f"{(v['b'] + v['end']) / 2:.4f}")
                .replace(f"@@{tag}S@@", f(v["s"], 3))
                .replace(f"@@{tag}J@@", f"{v['j']:#.3g}"))
    write_tex("fig_trace.tex", body)


FIG_TRACE = r"""\begin{figure}[t]
\centering
\begin{tikzpicture}[>=stealth]
\begin{groupplot}[
  group style={group size=1 by 2, vertical sep=15mm},
  width=\columnwidth, height=3.3cm, xmin=0, xmax=@@XMAX@@,
  ymin=@@YMIN@@, ymax=@@YMAX@@, xlabel={time (s)}, ylabel={power (W)},
  xlabel style={font=\scriptsize,yshift=1mm},
  ylabel style={font=\scriptsize,yshift=-1mm},
  tick label style={font=\tiny}, grid=both, grid style={gray!16},
  yticklabel style={/pgf/number format/fixed zerofill,
                    /pgf/number format/precision=1},
]
\nextgroupplot
\addplot[thick,blue!65!black] table[x=t,y=p] {tcad/data/trace_a53.dat};
\draw[<->] (axis cs:@@A1@@,@@YARR@@) -- (axis cs:@@A2@@,@@YARR@@);
\node[font=\scriptsize,anchor=south] at (axis cs:@@AMID@@,@@YARR@@)
  {@@N@@ images in @@AS@@\,s: @@AJ@@\,J};
\node[font=\tiny,anchor=south] at (axis cs:@@ASL1@@,@@YSL@@) {sleep};
\node[font=\tiny,anchor=south] at (axis cs:@@ASL2@@,@@YSL@@) {sleep};
\nextgroupplot
\addplot[thick,red!75!black] table[x=t,y=p] {tcad/data/trace_engine.dat};
\draw[<->] (axis cs:@@E1@@,@@YARR@@) -- (axis cs:@@E2@@,@@YARR@@);
\node[font=\scriptsize,anchor=west] at (axis cs:@@E2@@,@@YARR@@)
  {@@N@@ images in @@ES@@\,s: @@EJ@@\,J};
\node[font=\scriptsize,anchor=east] at (rel axis cs:0.99,0.45)
  {\textbf{@@TX@@$\times$ less time, @@EX@@$\times$ less energy}};
\node[font=\tiny,anchor=south] at (axis cs:@@ESL1@@,@@YSL@@) {sleep};
\node[font=\tiny,anchor=south] at (axis cs:@@ESL2@@,@@YSL@@) {sleep};
\end{groupplot}
\node[font=\scriptsize,anchor=north] at ([yshift=-0.5mm]group c1r1.outer south)
  {(a) Cortex-A53 core};
\node[font=\scriptsize,anchor=north] at ([yshift=-0.5mm]group c1r2.outer south)
  {(b) Approx-BR engine};
\end{tikzpicture}
\caption{Power of the board's core rail while a Cortex-A53 core (a) and
the engine of the policy at the 10\% budget (b) blur the image @@N@@ times.}
\label{fig:trace}
\end{figure}
"""


TAB_FPGA_TAGS = {"library": "Lib", "evoapprox": "Evo", "floor": "Floor",
                 "rules": "Rules", "ga": "Ga", "opact": "Opact",
                 "nsga2": "Nsga", "nsga2r": "NsgaRules"}

TAB_FPGA = r"""\begin{table}[t]
\caption{Maximum frequency (MHz) of the blur engine with each design of
Table~\ref{tab:budget} on the ZCU104 (bold: fastest per budget).}
\label{tab:fpga}
\centering\scriptsize
\setlength{\tabcolsep}{1.8pt}
\begin{tabular}{@@COLS@@}
\toprule
 & \multicolumn{@@NB@@}{c}{$\epsilon$ (\%)}\\
\cmidrule(l){2-@@NB1@@}
 & @@HEAD@@ \\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


# ---------------------------------------------------------------------------

def rules_table(D):
    """The cheapest rule design (in ADP) for each representative budget."""
    rules = [d for d in D["rules"] if d.get("exhaustive")]
    L = []
    for e in REPS:
        ok = [d for d in rules if d["MRED"] <= e]
        if not ok:
            continue
        d = min(ok, key=lambda x: x["adp"])
        r = d["row"]
        c = r.get("cell") or ""
        # the names of Tables I and II
        if c.startswith("AP42-"):
            from cells import APX42_NAMES
            cell = f"C4-{APX42_NAMES.index(c[5:]) + 1}"
        elif c.startswith("A3-"):
            cell = "C3-" + c[3:]
        elif c.startswith("A2-"):
            cell = "approx.\\ $2$:$2$"
        else:
            cell = "exact"
        L.append(f"{100 * e:g} & {r['t']} & {r['k']} & {cell} & "
                 f"{100 * d['MRED']:.3f} & {d['adp']:.0f} \\\\")
        # structure of the cheapest rule design at the two ends of the range
        h = d.get("hist") or {}
        if e in (REPS[0], REPS[-1]):
            end = "Lo" if e == REPS[0] else "Hi"
            mac(f"RulesDrop{end}", h.get("_dropped", 0))
            mac(f"RulesApx{end}", sum(v for k, v in h.items()
                                      if k.startswith(("A", "AP42"))))
            mac(f"RulesCells{end}", sum(v for k, v in h.items()
                                        if not k.startswith("_")))
    if L:
        write_tex("tab_rules.tex", TAB_RULES.replace("@@ROWS@@", "\n".join(L)))


TAB_RULES = r"""\begin{table}[t]
\caption{The cheapest rule design in ADP for each representative budget:
$t$ truncated columns, approximate cells of one type in columns $t$ to $k-1$,
exact cells above. MRED from all operand pairs.}
\label{tab:rules}
\centering\footnotesize
\begin{tabular}{rrrlrr}
\toprule
$\epsilon$ (\%) & $t$ & $k$ & Cell & MRED (\%) & ADP\\
\midrule
@@ROWS@@
\bottomrule
\end{tabular}
\end{table}
"""


def kconst(D):
    """What the compensation constant costs and does: the floor and rule
    trees synthesized with and without it, and the sign of the errors of the
    policy's and the rules' trees (err_sign.py)."""
    pairs = {}
    for d in D["floor"]:
        pairs.setdefault(("floor", d["family"], d["trunc"]), {})[
            bool(d.get("K"))] = d
    for d in D["rules"]:
        r = d["row"]
        pairs.setdefault(("rules", r["t"], r["k"], r.get("cell")), {})[
            bool(d.get("K"))] = d
    inc, worse = [], []
    for p in pairs.values():
        if len(p) == 2:
            inc.append(p[True]["adp"] / p[False]["adp"] - 1)
            if p[True].get("exhaustive") and p[False].get("exhaustive"):
                worse.append(p[True]["MRED"] / p[False]["MRED"])
    if inc:
        mac("KCostN", len(inc))
        mac("KCostMed", f(100 * float(np.median(inc)), 1))
        mac("KCostMax", f(100 * max(inc), 0))
    if worse:
        mac("KMredMed", f(float(np.median(worse)), 1))
        mac("KMredWorse", sum(1 for w in worse if w > 1))
        mac("KMredN", len(worse))
    # budgets at which the cheapest floor or rule design is one of the
    # uncompensated variants that the comparison adds
    added = {id(d) for d in D["rules"]
             if d["row"].get("netlist", "").endswith("_K0.v")}
    added |= {id(p[False]) for k, p in pairs.items()
              if k[0] == "floor" and len(p) == 2}
    base = [d for d in D["floor"] + D["rules"] if d.get("exhaustive")]
    if added and base:
        n = 0
        for e in GRID:
            ok = [d for d in base if d["MRED"] <= e]
            n += bool(ok) and id(min(ok, key=lambda d: d["adp"])) in added
        mac("KZeroBest", n)
    es = TD._load(os.path.join(TD.TC, "err_sign.json"))
    if es:
        rl = [v for s in SEEDS for v in es.get(f"rl_s{s}", [])]
        mac("ErrPosRl", f(100 * float(np.nanmedian(rl)), 0))
        mac("ErrPosRules", f(100 * float(np.nanmedian(es["rules"])), 0))


def inxa():
    """Published inexact full adders InXA1/InXA3 in our flow (char_inxa.py)
    against the library cells with the same mean |error|."""
    x = TD._load(os.path.join(TD.TC, "char_inxa.json"))
    if not x:
        return
    with open(os.path.join(HERE, "cell_char.json")) as fh:
        char = json.load(fh)
    for name, word, ref in (("InXA1", "One", "A3-2"),
                            ("InXA3", "Three", "A3-1")):
        mac(f"Inxa{word}Area", f(x[name]["area"], 2))
        mac(f"Inxa{word}AreaPct",
            f(100 * x[name]["area"] / char[ref]["area"], 0))
    mac("CThreeOneArea", f(char["A3-1"]["area"], 2))
    mac("CThreeTwoArea", f(char["A3-2"]["area"], 2))


def dspace():
    """Spread of the Knuth estimate of the design-space size (dspace.py)."""
    ds = TD._load(os.path.join(TD.RES, "dspace.json"), [])
    by = {r["n"]: r for r in ds}
    if 16 in by and "pct_full" in by[16]:
        r = by[16]
        mac("Nprobe", r["nprobe"])
        mac("DspaceSixteenLo", f(r["pct_full"][1], 0))      # 25th percentile
        mac("DspaceSixteenHi", f(r["pct_full"][2], 0))      # 75th percentile
        mac("DspaceSixteenMean", f(r["log10_mean_full"], 0))


def main():
    D = load_all()
    dspace()
    inxa()
    rules_table(D)
    methodology(D)
    dd = D["exact"]["dadda"]
    res1 = compare(D, "P1", TM.ADP, "ADP", dd["adp"])
    res2 = compare(D, "P2", TM.ADP, "ADP", dd["adp"])
    if "e_op" in dd:
        rese = compare(D, "P1", TM.EOP, "EOP", dd["e_op"])
    else:
        rese = None
    budget_table(res1, rese)
    opact_stats(D)
    protocol_table(D, res1)
    plot_data(D, res1, res2)
    policy_stats(D)
    policy_stats(D, "sim10", "S")
    policy_stats(D, "kappa", "K")
    topk_stats(D)
    amortization(D)
    composition(D, "rl_ans")
    composition(D, "rl10", "S")
    composition(D, "rlk", "K")
    kconst(D)
    ablation(D)
    half_training(D)
    samples_study(D)
    widths()
    applications(D)
    fpga()
    with open(os.path.join(OUT, "numbers_tcad.tex"), "w") as fh:
        fh.write("% generated by gen_tcad.py -- do not edit\n")
        fh.write("\n".join(M) + "\n")
    print("\n".join(M))


if __name__ == "__main__":
    main()
