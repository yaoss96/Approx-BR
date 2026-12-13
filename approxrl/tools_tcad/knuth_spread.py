"""Spread of the Knuth probes behind the design-space figure (same seed and
probe order as dspace.main, so the medians reproduce results/dspace.json)."""
import sys, json
import numpy as np
sys.path.insert(0, sys.argv[1])
import dspace
rng = np.random.default_rng(0)
out = []
for n in (6, 8, 12, 16):
    full = np.array([dspace.probe(n, rng)[0] for _ in range(400)])
    ex = np.array([dspace.probe(n, rng, dspace.exact_only_mask())[0] for _ in range(400)])
    dspace.probe(n, rng)
    q = lambda x: [float(v) for v in np.percentile(x, [5, 25, 50, 75, 95])]
    out.append(dict(n=n, full=q(full), exact=q(ex),
                    log10_mean_full=float(np.log10(np.mean(10.0 ** (full - full.max()))) + full.max())))
    print(n, ["%.1f" % v for v in q(full)], ["%.1f" % v for v in q(ex)], "log10(mean)=%.1f" % out[-1]["log10_mean_full"], flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
