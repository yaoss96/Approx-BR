"""Structural PPA model + periodic-synthesis calibration (Contribution 3).

Tier 2: an O(#cells) estimate of area / delay / power built from per-cell
Nangate45 characterisation.
Tier 3: a ridge regression on structural features, refit online against real
Yosys+OpenROAD results, which removes the systematic bias of tier 2 (synthesis
restructures logic, and how much it can restructure depends on how approximate
the tree is).
"""

from __future__ import annotations

import json
import os

import numpy as np

from cells import ACTIONS, N_ACTIONS, _vname, cell_verilog
import synth

HERE = os.path.dirname(os.path.abspath(__file__))
CHAR_PATH = os.environ.get("APRL_CHAR", os.path.join(HERE, "cell_char.json"))


# ---------------------------------------------------------------------------
# Per-cell characterisation
# ---------------------------------------------------------------------------

def characterize(force=False):
    """Synthesize every library cell on its own to get area / delay / energy."""
    if os.path.exists(CHAR_PATH) and not force:
        with open(CHAR_PATH) as f:
            return json.load(f)
    out = {}
    for a in ACTIONS:
        if a.kind not in ("exact", "apx"):
            continue
        v = cell_verilog(a)
        top = f"cell_{_vname(a.name)}"
        r = synth.synth(v, top=top, tag=a.name)
        out[a.name] = dict(area=r["area"], delay=r.get("delay", 0.0),
                           power=r.get("p_total", 0.0),
                           n_gates=r.get("n_gates", 0))
        print(f"  {a.name:14s} area={r['area']:7.3f} "
              f"delay={r.get('delay', 0):6.4f} ns  gates={r.get('n_gates')}")
    with open(CHAR_PATH, "w") as f:
        json.dump(out, f, indent=1)
    return out


def delay_table(char):
    """Cell name -> (t_sum, t_carry) used by the tree's arrival-time model."""
    d = {}
    for k, v in char.items():
        t = v["delay"]
        d[k] = (t, t)
    return d


# ---------------------------------------------------------------------------
# Tier-2 structural model
# ---------------------------------------------------------------------------

CPA_A, CPA_B = 2.30, 0.0355     # fitted below: area/delay of the final CPA
                                # per output bit (refreshed by calibrate())
# another technology (tools_tcad/in_asap7.py) rescales them
CPA_A = float(os.environ.get("APRL_CPA_A", CPA_A))
CPA_B = float(os.environ.get("APRL_CPA_B", CPA_B))


class StructuralPPA:
    def __init__(self, char):
        self.char = char
        self.area = {k: v["area"] for k, v in char.items()}
        self.delay = {k: v["delay"] for k, v in char.items()}
        self.power = {k: v["power"] for k, v in char.items()}

    def features(self, tree, act=None):
        """Structural feature vector used by tier 2 and by the calibrator."""
        n = tree.n
        hist = np.zeros(N_ACTIONS, dtype=np.float64)
        area = 0.0
        pw = 0.0
        for c in tree.cells:
            i = ACTIONS.index(c.spec)
            hist[i] += 1
            area += self.area[c.spec.name]
            pw += self.power[c.spec.name]
        ncol = tree.ncol
        cpa_bits = ncol
        area += CPA_A * cpa_bits
        depth = tree.critical_path()
        drop_mass = sum(2.0 ** s.col for s in tree.dropped)
        drop_mass /= (2.0 ** ncol)
        napx = sum(1 for c in tree.cells if c.spec.kind == "apx")
        f = np.concatenate([
            hist,
            [len(tree.cells), napx, napx / max(1, len(tree.cells)),
             depth, drop_mass, len(tree.dropped),
             area, pw, cpa_bits,
             np.mean([len(v) for v in tree.cols]),
             ],
        ])
        return f, dict(area=area, delay=depth + CPA_B * cpa_bits, power=pw)

    def predict(self, tree):
        _, raw = self.features(tree)
        return raw


# ---------------------------------------------------------------------------
# Tier-3 calibrator
# ---------------------------------------------------------------------------

class Calibrator:
    """Ridge regression from structural features to true synthesis results."""

    TARGETS = ("area", "delay", "power")

    def __init__(self, lam=1.0):
        self.lam = lam
        self.X = []
        self.Y = {t: [] for t in self.TARGETS}
        self.W = {}
        self.mu = None
        self.sd = None

    def add(self, feat, real):
        self.X.append(np.asarray(feat, dtype=np.float64))
        self.Y["area"].append(real["area"])
        self.Y["delay"].append(real["delay"])
        self.Y["power"].append(real["p_total"])

    def n(self):
        return len(self.X)

    def fit(self):
        if self.n() < 8:
            return False
        X = np.array(self.X)
        self.mu = X.mean(0)
        self.sd = X.std(0) + 1e-9
        Z = np.hstack([(X - self.mu) / self.sd, np.ones((len(X), 1))])
        for t in self.TARGETS:
            y = np.array(self.Y[t])
            A = Z.T @ Z + self.lam * np.eye(Z.shape[1])
            self.W[t] = np.linalg.solve(A, Z.T @ y)
        return True

    def ready(self):
        return bool(self.W)

    def apply(self, feat, raw):
        if not self.ready():
            return dict(area=raw["area"], delay=raw["delay"], power=raw["power"])
        z = np.concatenate([(np.asarray(feat) - self.mu) / self.sd, [1.0]])
        out = {}
        for t in self.TARGETS:
            out[t] = float(max(1e-9, z @ self.W[t]))
        return out

    def report(self):
        """Leave-one-out-ish in-sample fit quality."""
        if not self.ready():
            return {}
        X = np.array(self.X)
        Z = np.hstack([(X - self.mu) / self.sd, np.ones((len(X), 1))])
        out = {}
        for t in self.TARGETS:
            y = np.array(self.Y[t])
            p = Z @ self.W[t]
            mape = float(np.mean(np.abs(p - y) / np.maximum(np.abs(y), 1e-12)))
            ss = 1.0 - np.sum((p - y) ** 2) / max(1e-12, np.sum((y - y.mean()) ** 2))
            out[t] = dict(mape=mape, r2=float(ss))
        return out

    def state(self):
        return dict(X=[x.tolist() for x in self.X], Y=self.Y)

    def load(self, st):
        self.X = [np.array(x) for x in st["X"]]
        self.Y = st["Y"]
        self.fit()


if __name__ == "__main__":
    ch = characterize(force=True)
    print(f"\ncharacterised {len(ch)} cells")
