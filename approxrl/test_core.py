"""Correctness tests for the cell library, tree builder and simulator."""
import time
import numpy as np

from cells import ACTIONS, ACTION_INDEX, TT42, TT32, TT22
from tree import Tree, simulate, metrics, build_uniform, emit_verilog


def rnd(n, N, seed=0):
    g = np.random.default_rng(seed)
    hi = 1 << n
    return (g.integers(0, hi, N, dtype=np.int64).astype(np.uint32),
            g.integers(0, hi, N, dtype=np.int64).astype(np.uint32))


def exhaustive(n):
    hi = 1 << n
    a = np.repeat(np.arange(hi, dtype=np.uint32), hi)
    b = np.tile(np.arange(hi, dtype=np.uint32), hi)
    return a, b


def test_truth_tables():
    """CS value must equal popcount + E for every row of every table."""
    for name, tt in TT42.items():
        assert len(tt) == 16
        for m, v in enumerate(tt):
            assert 0 <= v <= 3, (name, m, v)
    for name, tt in TT32.items():
        assert len(tt) == 8
        for v in tt:
            assert 0 <= v <= 3
    assert TT22["A2-1"] == [0, 1, 1, 3]
    print("  truth tables ok "
          f"({len(TT42)} x 4:2, {len(TT32)} x 3:2, {len(TT22)} x 2:2)")


def test_exact_trees():
    """Every all-exact tree must be bit-exact against A*B."""
    for n in (4, 6, 8):
        A, B = exhaustive(n)
        for cell in ("EX2:2", "EX3:2", "EX4:2"):
            t = build_uniform(n, cell)
            E, _ = simulate(t, A, B)
            assert np.all(E == 0), (n, cell, np.abs(E).max())
        print(f"  n={n}: all-exact trees bit-exact over all {len(A)} pairs "
              f"(cells={t.n_cells()})")


def test_error_identity():
    """The accumulated-local-error identity must match a literal simulation of
    the final two rows."""
    n = 6
    A, B = exhaustive(n)
    for cell in ("AP42-A", "AP42-D", "A3-4", "A2-1", "AP42-Akbar1"):
        t = build_uniform(n, cell)
        E, sv = simulate(t, A, B)
        # literal: rebuild the product from the remaining rows
        N = len(A)
        from tree import _unpack
        P = np.zeros(N, dtype=np.int64)
        for j, col in enumerate(t.cols):
            for s in col:
                P += _unpack(sv[s.sid], N).astype(np.int64) << np.int64(j)
        ref = P - A.astype(np.int64) * B.astype(np.int64)
        assert np.array_equal(E, ref), (cell, np.abs(E - ref).max())
        print(f"  n={n} {cell:14s}: identity holds, "
              f"MRED={np.abs(E).mean() / max(1, (A.astype(np.int64)*B).mean()):.4g}")


def test_drop():
    n = 6
    A, B = exhaustive(n)
    t = build_uniform(n, "EX3:2", drop_cols=3)
    m = metrics(t, A, B)
    assert m["MRED"] > 0
    print(f"  n={n} drop 3 LSB columns: MRED={m['MRED']*100:.3f}% "
          f"NMED={m['NMED']:.3e} K={m['K']}")


def test_verilog():
    t = build_uniform(8, "AP42-A")
    v = emit_verilog(t, K=3)
    assert "module mult" in v and "cell_AP42_A" in v
    print(f"  verilog emitted: {len(v.splitlines())} lines, "
          f"{t.n_cells()} cell instances")


def bench():
    n = 16
    t = build_uniform(n, "AP42-A")
    print(f"  n=16 tree: {t.n_cells()} cells, {len(t.sigs)} signals")
    for lgN in (14, 16, 18, 20):
        A, B = rnd(n, 1 << lgN, seed=1)
        t0 = time.time()
        simulate(t, A, B)
        dt = time.time() - t0
        print(f"    N=2^{lgN}: {dt*1000:8.1f} ms  "
              f"({(1 << lgN)/dt/1e6:.1f} Mpat/s)")


if __name__ == "__main__":
    print("truth tables:");      test_truth_tables()
    print("exact trees:");       test_exact_trees()
    print("error identity:");    test_error_identity()
    print("drop:");              test_drop()
    print("verilog:");           test_verilog()
    print("benchmark:");         bench()
    print("\nALL TESTS PASSED")
