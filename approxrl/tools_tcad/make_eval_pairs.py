"""Rebuild the evaluation pair files of run_baselines.py (same seed, same
generator), which no longer exist on this machine."""
import os, sys
import numpy as np
out = sys.argv[1]
for bits, name in ((16, "pairs_eval.bin"), (15, "pairs15_eval.bin")):
    g = np.random.default_rng(20260812)
    hi = 1 << bits
    A = g.integers(0, hi, 4194304, dtype=np.int64).astype(np.uint32)
    B = g.integers(0, hi, 4194304, dtype=np.int64).astype(np.uint32)
    arr = np.empty(2 * len(A), dtype=np.uint32)
    arr[0::2], arr[1::2] = A, B
    arr.tofile(os.path.join(out, name))
    print(name, A[:3], B[:3], int(A.sum()) % 1000003)
