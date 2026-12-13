import os, sys, resource
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import exact_trees as et
N = 1 << int(sys.argv[1])
rng = np.random.default_rng(1)
A = rng.integers(0, 1 << 16, N, dtype=np.uint64); B = rng.integers(0, 1 << 16, N, dtype=np.uint64)
t = et.build("dadda", 16, trunc=4)
print("cells", len(t.cells), "max sig names", t.nsig)
P = t.evaluate(A, B, 0)
print("after evaluate  maxrss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
K, P = et.best_K(t, A, B)
print("after best_K    maxrss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)
m = et.error_metrics(P, A, B, 16)
print("after metrics   maxrss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, m)
