"""Turn the raw result JSON into the LaTeX tables and pgfplots data used by the
paper.  Nothing here recomputes anything -- it only formats measured numbers."""

from __future__ import annotations

import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
PAPER = os.path.join(os.path.dirname(HERE), "paper", "data")
os.makedirs(PAPER, exist_ok=True)


def load(name, default=None):
    p = os.path.join(RES, name)
    if not os.path.exists(p):
        return default
    with open(p) as f:
        return json.load(f)


def clean_baselines15(rows, max_mred=0.5):
    """Baselines usable on non-negative 15-bit operands.

    Two thirds of the published designs implement signed arithmetic, so they
    are meaningless on full-range unsigned operands but perfectly comparable on
    non-negative operands that fit in 15 bits, where the signed and unsigned
    interpretations coincide.  This is the larger and therefore harder
    comparison, and it brings the Booth and logarithmic families back in.
    """
    out, seen = [], set()
    for r in rows:
        if "MRED15" not in r or "area" not in r:
            continue
        if not np.isfinite(r["MRED15"]) or r["MRED15"] >= max_mred:
            continue
        key = (round(r["MRED15"], 12), round(r["area"], 3),
               round(r["delay"], 5))
        if key in seen:
            continue
        seen.add(key)
        q = dict(r)
        q["MRED"], q["NMED"] = r["MRED15"], r.get("NMED15", float("nan"))
        q["power"] = r.get("power", r.get("p_total"))
        out.append(q)
    return out


def as15(ours):
    """Our design points expressed on the 15-bit protocol."""
    out = []
    for r in ours:
        if not r.get("feasible") or r.get("MRED15") is None:
            continue
        q = dict(r)
        q["MRED"], q["NMED"] = r["MRED15"], r.get("NMED15")
        out.append(q)
    return out


def clean_baselines(rows, max_mred=0.5):
    """Drop broken designs and de-duplicate parameter sweeps that turned out to
    produce identical circuits."""
    out, seen = [], set()
    for r in rows:
        if not r.get("ok") or "MRED" not in r or "area" not in r:
            continue
        if r["MRED"] >= max_mred or not np.isfinite(r["MRED"]):
            continue
        key = (round(r["MRED"], 12), round(r["NMED"], 14),
               round(r["area"], 3), round(r["delay"], 5))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def pareto(points, xkey="MRED", ykey="adp"):
    """Lower-left Pareto front."""
    pts = sorted(points, key=lambda r: (r[xkey], r[ykey]))
    front, best = [], float("inf")
    for r in pts:
        if r[ykey] < best - 1e-12:
            best = r[ykey]
            front.append(r)
    return front


def nondominated(pts, xk, yk):
    """Points not dominated by any other, minimising both coordinates."""
    out = []
    for p in pts:
        if not any(q is not p and q[xk] <= p[xk] and q[yk] <= p[yk]
                   and (q[xk] < p[xk] or q[yk] < p[yk]) for q in pts):
            out.append(p)
    return sorted(out, key=lambda r: r[xk])


def pareto_share(ours, base, metric="adp"):
    """Membership of the *global* Pareto front over the union of all designs.

    This is the question a reader actually has --- not `how often do we win a
    constrained query' but `is this design family on the frontier at all'.
    """
    pts = []
    for r in base:
        pts.append(dict(src="base", name=r["name"], MRED=r["MRED"],
                        adp=r["area"] * r["delay"],
                        pdp=r["power"] * r["delay"], area=r["area"]))
    for r in ours:
        if not r.get("feasible"):
            continue
        pts.append(dict(src="ours", name="Approx-RL", MRED=r["MRED"],
                        adp=r["area"] * r["delay"],
                        pdp=r["power"] * r["delay"], area=r["area"]))
    f = nondominated(pts, "MRED", metric)
    n_ours = sum(1 for p in f if p["src"] == "ours")
    # where does the baseline part of the front sit?
    b = [p for p in f if p["src"] == "base"]
    return dict(total=len(f), ours=n_ours,
                share=(n_ours / len(f) if f else float("nan")),
                base_names=[p["name"] for p in b],
                base_mred_max=(max(p["MRED"] for p in b) if b else None))


def sota_rate(ours, base, eps_grid, prefs=("ADP", "PDP", "AREA")):
    """For each (budget, preference) ask which design is optimal subject to
    MRED <= budget, over the union of all libraries and our policy."""
    keyf = {"ADP": lambda r: r["area"] * r["delay"],
            "PDP": lambda r: r["power"] * r["delay"],
            "AREA": lambda r: r["area"]}
    res = {}
    detail = []
    for pref in prefs:
        f = keyf[pref]
        win = 0
        tot = 0
        # A design is a design: pool everything the policy produced, whatever
        # preference guided its generation, and let the query pick the best
        # feasible one.  This is what a user of the trained model would do.
        mine = [r for r in ours if r.get("feasible")]
        for eps in eps_grid:
            cand_b = [r for r in base if r["MRED"] <= eps]
            cand_o = [r for r in mine if r["MRED"] <= eps]
            if not cand_b and not cand_o:
                continue
            tot += 1
            bb = min((f(r) for r in cand_b), default=float("inf"))
            oo = min((f(r) for r in cand_o), default=float("inf"))
            w = oo < bb
            win += bool(w)
            detail.append(dict(pref=pref, eps=float(eps), ours=oo, best_base=bb,
                               win=bool(w),
                               gain=(bb - oo) / bb if np.isfinite(bb) and bb > 0
                               else None))
        res[pref] = dict(win=win, total=tot,
                         rate=(win / tot if tot else float("nan")))
    return res, detail


def matched_gain(ours, base, tol=0.10):
    """Improvement versus the best baseline within +-tol relative MRED."""
    g = {"adp": [], "pdp": []}
    for r in ours:
        if not r.get("feasible") or r.get("pref") != "ADP":
            continue
        lo, hi = r["MRED"] * (1 - tol), r["MRED"] * (1 + tol)
        near = [b for b in base if lo <= b["MRED"] <= hi]
        if not near:
            continue
        badp = min(b["area"] * b["delay"] for b in near)
        bpdp = min(b["power"] * b["delay"] for b in near)
        g["adp"].append(1 - (r["area"] * r["delay"]) / badp)
        g["pdp"].append(1 - (r["power"] * r["delay"]) / bpdp)
    return {k: (float(np.mean(v)) if v else None, len(v)) for k, v in g.items()}


def fmt(x, n=3):
    return "---" if x is None or not np.isfinite(x) else f"{x:.{n}f}"


def write_dat(name, rows, header):
    p = os.path.join(PAPER, name)
    with open(p, "w") as f:
        f.write("# " + " ".join(header) + "\n")
        for r in rows:
            f.write(" ".join(str(v) for v in r) + "\n")
    return p


def main():
    base = clean_baselines(load("baselines.json", []))
    ours = load("approxrl.json", [])
    exact = load("exact.json", {})
    print(f"baselines usable: {len(base)}   our design points: "
          f"{sum(1 for r in ours if r.get('feasible'))}")

    for r in base:
        r["power"] = r.get("power", r.get("p_total"))
        r["adp"] = r["area"] * r["delay"]
        r["pdp"] = r["power"] * r["delay"] * 1e3

    eps_grid = np.logspace(np.log10(5e-4), np.log10(1e-1), 32)
    rates, detail = sota_rate(ours, base, eps_grid)
    gains = matched_gain(ours, base)

    summary = dict(n_baselines=len(base), rates=rates, matched_gain=gains,
                   exact=exact)
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    with open(os.path.join(PAPER, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)

    print("\nSOTA rate:")
    for k, v in rates.items():
        print(f"  {k}: {v['win']}/{v['total']} = {100*v['rate']:.1f}%")
    print(f"matched-MRED gain: ADP {gains['adp']}, PDP {gains['pdp']}")

    # ---- plot data --------------------------------------------------------
    write_dat("pareto_base.dat",
              [(r["MRED"] * 100, r["adp"], r["pdp"]) for r in base
               if r["MRED"] > 0],
              ["mred_pct", "adp", "pdp"])
    ao = [r for r in ours if r.get("feasible") and r["pref"] == "ADP"]
    write_dat("pareto_ours.dat",
              [(r["MRED"] * 100, r["area"] * r["delay"],
                r["power"] * r["delay"] * 1e3) for r in
               pareto(ao, "MRED", "adp")],
              ["mred_pct", "adp", "pdp"])
    write_dat("budget.dat",
              [(r["eps"] * 100, r["MRED"] * 100) for r in ours
               if r.get("feasible") and r["pref"] == "ADP"],
              ["eps_pct", "mred_pct"])
    return summary


if __name__ == "__main__":
    main()
