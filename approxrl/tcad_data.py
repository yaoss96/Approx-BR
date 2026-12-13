"""Load every design of the journal experiments with its exhaustive error and
simulation-based power, keyed by the hash of its netlist.

Each design is a dict with: family, seed, pref, eps (query budget, if any),
MRED/NMED/WCE/bias/ER (exhaustive P1), MRED15 (exhaustive P2), area, delay
(synthesis), p_vl (vectorless power), p_zero and p_dly (simulated power, W),
adp, e_op (energy per operation at 2 ns, from the delay-annotated power),
pdp, and the netlist source.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
TC = os.path.join(RES, "tcad")
T_CLK_NS = 2.0


def _load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


EXH = None
GLP = None


def caches():
    global EXH, GLP
    if EXH is None:
        EXH = _load(os.path.join(TC, "exhaustive_cache.json"), {})
        GLP = _load(os.path.join(TC, "glpower_cache.json"), {})
    return EXH, GLP


def annotate(d, src, operand_bits=None):
    """Attach exhaustive metrics and simulated power to design d."""
    exh, glp = caches()
    k = hashlib.sha1(src.encode()).hexdigest()
    e = exh.get(k)
    if e:
        for tag, suf in (("P1", ""), ("P2", "15")):
            for q in ("MRED", "NMED", "ER", "WCE", "bias", "over"):
                d[q + suf] = e[tag][q]
        d["exhaustive"] = True
    from run_glpower import NVEC
    g = glp.get(hashlib.sha1((src + f"|{operand_bits}|{NVEC}").encode())
                .hexdigest())
    if g:
        d["p_vl"] = g["vectorless"]["total"]
        d["p_zero"] = g["zero"]["total"]
        d["p_dly"] = g["delay"]["total"]
        d["e_op"] = 1e3 * d["p_dly"] * T_CLK_NS            # pJ
        d["pdp_sim"] = 1e3 * d["p_dly"] * d["delay"]        # pJ
    d["adp"] = d["area"] * d["delay"]
    d["key"] = k
    return d


def rows_designs(path, ddir, family, seed=None):
    data = _load(path)
    if data is None:
        return []
    rows = data["rows"] if isinstance(data, dict) else data
    out = []
    for r in rows:
        if not r.get("netlist") or "area" not in r:
            continue
        vf = os.path.join(ddir, r["netlist"])
        if not os.path.exists(vf):
            continue
        with open(vf) as f:
            src = f.read()
        d = dict(family=family, seed=seed, pref=r.get("pref"),
                 eps=r.get("eps"), area=r["area"], delay=r["delay"],
                 p_vl_synth=r.get("power"), sampled_MRED=r.get("MRED"),
                 sampled_feasible=r.get("feasible"), K=r.get("K"),
                 hist=r.get("hist"), cells=r.get("cells"),
                 repaired=r.get("repaired"), verified=r.get("verified"),
                 seconds=r.get("seconds"), row=r, vfile=vf)
        out.append(annotate(d, src))
    return out


def floor_designs():
    import exact_trees as et
    from cells import library_verilog
    out = []
    for r in _load(os.path.join(RES, "p0_trunc.json"), []):
        t = et.build(r["kind"], 16, trunc=r["trunc"])
        src = library_verilog() + "\n" + t.verilog(K=r["K"])
        out.append(annotate(dict(family="floor-" + r["kind"], trunc=r["trunc"],
                                 area=r["area"], delay=r["delay"], K=r["K"],
                                 sampled_MRED=r["MRED"]), src))
    return out


def library_designs():
    import baselines as B
    import run_baselines as RB
    info = {r["name"] + "|" + r["lib"]: r
            for r in _load(os.path.join(RES, "baselines.json"), [])}
    out = []
    for d in B.all_designs():
        r = info.get(d["name"] + "|" + d["lib"], {})
        if "area" not in r or not (r.get("ok") or r.get("ok15")):
            continue
        src = "\n".join(open(s, encoding="utf-8", errors="replace").read()
                        for s in d["srcs"]) + "\n" + RB.wrap(d)
        x = annotate(dict(family="library", name=d["name"], lib=d["lib"],
                          area=r["area"], delay=r["delay"], ok=r.get("ok"),
                          ok15=r.get("ok15"), sampled_MRED=r.get("MRED")),
                     src, operand_bits=None if r.get("ok") else 15)
        out.append(x)
    return out


def exact_designs():
    import exact_trees as et
    from cells import library_verilog
    from ppa import characterize, delay_table
    from tree import build_uniform, emit_verilog
    p0 = _load(os.path.join(RES, "p0_exact.json"), {})
    delays = delay_table(characterize())
    out = {}
    for nm in ("EX4:2", "EX3:2"):
        t = build_uniform(16, nm, delays)
        src = library_verilog() + "\n" + emit_verilog(t, K=0)
        r = p0[f"greedy {nm}"]
        out[f"greedy {nm}"] = annotate(dict(area=r["area"], delay=r["delay"],
                                            cells=r["cells"]), src)
    for kind in ("dadda", "wallace"):
        src = library_verilog() + "\n" + et.build(kind, 16).verilog(K=0)
        r = p0[kind]
        out[kind] = annotate(dict(area=r["area"], delay=r["delay"],
                                  cells=r["cells"]), src)
    return out


# policy runs: the main runs with the simulated mask at slack 0.8 ("sim"),
# the same at slack 1.0 ("sim10"), and the runs with the kappa-proxy mask of
# the conference version ("kappa")
RUNS = {"sim": ("sim08_s{}", "sim08_s{}"), "sim10": ("sim_s{}", "sim_s{}"),
        "kappa": ("main_s{}", "rl_s{}")}
FAMILY = {"sim": "rl", "sim10": "rl-slack1", "kappa": "rl-kappa"}


def rl_designs(seeds=(0, 1, 2), verified=True, mask="sim"):
    run_fmt, res_fmt = RUNS[mask]
    out = []
    for s in seeds:
        run = os.path.join(HERE, "runs", "tcad", run_fmt.format(s))
        res = res_fmt.format(s)
        path = os.path.join(TC, f"{res}_verified.json" if verified
                            else f"{res}.json")
        if verified and not os.path.exists(path):
            path = os.path.join(TC, f"{res}.json")
        out += rows_designs(path, os.path.join(run, "designs"), FAMILY[mask],
                            s)
    return out


def topk_designs(seeds=(0, 1, 2), run_fmt="sim08_s{}", prefs=("ADP", "PDP"),
                 tag="m125k8", family="rl"):
    """Every synthesized candidate of the revised inference protocol (queries
    at eps / rho, k candidates per query), area--delay and power--delay
    query sets in separate files, and the repaired answers of the queries
    none of whose candidates met the budget (repaired=True, rank None)."""
    out = []
    for s in seeds:
        run = os.path.join(HERE, "runs", "tcad", run_fmt.format(s))
        for p in prefs:
            sfx = "" if p == "ADP" else "_" + p.lower()
            stem = os.path.join(TC, f"{run_fmt.format(s)}_{tag}{sfx}")
            ddir = os.path.join(run, f"designs_{tag}{sfx}")
            out += rows_designs(stem + ".json", ddir, family, s)
            out += [d for d in rows_designs(stem + "_repair.json", ddir,
                                            family, s) if d.get("repaired")]
    return out


def search_designs(name, family, seed=None):
    path = os.path.join(TC, name + ".json")
    return rows_designs(path, os.path.join(TC, name + "_designs"), family, seed)


def twin_designs():
    """K=0 variants of the compensated designs of the searches and the
    policies (run_ktwins.py), keyed by (family, seed)."""
    out = {}
    names = ["ktwins"] + sorted(
        os.path.splitext(os.path.basename(p))[0]
        for p in glob.glob(os.path.join(TC, "ktwins_*.json")))
    for name in names:
        for d in search_designs(name, "twin"):
            d["family"], d["seed"] = d["row"]["family"], d["row"]["seed"]
            out.setdefault((d["family"], d["seed"]), []).append(d)
    return out
