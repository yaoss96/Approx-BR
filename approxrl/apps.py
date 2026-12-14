"""Application-level quality study.

Three kernels, all fully reproducible offline:
  * image blending   (8-bit pixels x 8-bit alpha)   -> PSNR / SSIM
  * 5x5 Gaussian smoothing (8-bit pixels x 8-bit taps) -> PSNR / SSIM
  * 128x128x128 GEMM with 16-bit operands           -> relative Frobenius error

For the 8-bit kernels the whole 256x256 approximate product table is
pre-computed by simulating the tree on all 65 536 operand pairs, so the
application results are exact, not sampled.
"""

from __future__ import annotations

import json
import os

import numpy as np
from scipy import ndimage

from tree import simulate

HERE = os.path.dirname(os.path.abspath(__file__))


SHIFT = 8          # 8-bit operands occupy the top half of the 16-bit datapath


def product_table(tree, K, bits=8, shift=SHIFT):
    """Exact 2**bits x 2**bits table of approximate products.

    The 8-bit operands are placed in the *upper* bits of the 16-bit datapath
    and the product is shifted back, which is how fixed-point data is actually
    fed to a 16-bit multiplier.  Zero-extending instead would leave every
    product three orders of magnitude below the range the design was
    characterised for, where its static compensation constant dominates --- a
    real limitation of constant-compensated designs, but a statement about
    operand range rather than about approximation quality.
    """
    m = 1 << bits
    a = np.repeat(np.arange(m, dtype=np.uint32), m) << shift
    b = np.tile(np.arange(m, dtype=np.uint32), m) << shift
    E, _ = simulate(tree, a, b)
    p = a.astype(np.int64) * b.astype(np.int64) + E + K
    n = tree.n
    p = ((a.astype(np.int64) * b.astype(np.int64) + E + K)
         & ((1 << (2 * n)) - 1))
    return (p >> (2 * shift)).reshape(m, m)


def amul16(tree, K, X, Y):
    """Approximate 16-bit multiply on flat uint32 arrays (vectorised)."""
    X = np.ascontiguousarray(X, dtype=np.uint32)
    Y = np.ascontiguousarray(Y, dtype=np.uint32)
    n = len(X)
    pad = (-n) % 64
    if pad:
        X = np.concatenate([X, np.zeros(pad, np.uint32)])
        Y = np.concatenate([Y, np.zeros(pad, np.uint32)])
    E, _ = simulate(tree, X, Y)
    return (X.astype(np.int64) * Y.astype(np.int64) + E + K)[:n]


# ---------------------------------------------------------------------------
# quality metrics
# ---------------------------------------------------------------------------

def psnr(ref, test, peak=255.0):
    mse = float(np.mean((ref.astype(np.float64) - test.astype(np.float64)) ** 2))
    if mse <= 0:
        return float("inf")
    return 10.0 * np.log10(peak * peak / mse)


def ssim(ref, test, peak=255.0, sigma=1.5):
    a = ref.astype(np.float64)
    b = test.astype(np.float64)
    C1, C2 = (0.01 * peak) ** 2, (0.03 * peak) ** 2
    g = lambda z: ndimage.gaussian_filter(z, sigma, mode="reflect")
    ma, mb = g(a), g(b)
    saa, sbb, sab = g(a * a) - ma * ma, g(b * b) - mb * mb, g(a * b) - ma * mb
    num = (2 * ma * mb + C1) * (2 * sab + C2)
    den = (ma ** 2 + mb ** 2 + C1) * (saa + sbb + C2)
    return float(np.mean(num / den))


# ---------------------------------------------------------------------------
# inputs
# ---------------------------------------------------------------------------

def load_image():
    import matplotlib
    p = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data",
                     "sample_data", "grace_hopper.jpg")
    import matplotlib.image as mpimg
    im = mpimg.imread(p)
    if im.ndim == 3:
        im = (0.299 * im[..., 0] + 0.587 * im[..., 1] + 0.114 * im[..., 2])
    return np.clip(np.round(im), 0, 255).astype(np.uint8)


def load_tcad_image():
    """The test image of the journal version: scikit-image's coffee
    photograph (CC0), in gray levels as load_image(), its central 512
    columns (400 x 512), the row length of the FPGA engines' line buffer."""
    from skimage import data
    im = data.coffee().astype(np.float64)
    im = 0.299 * im[..., 0] + 0.587 * im[..., 1] + 0.114 * im[..., 2]
    im = im[:, 44:556]
    return np.clip(np.round(im), 0, 255).astype(np.uint8)


def second_image(shape, seed=3):
    """A deterministic second operand for blending: a smoothed noise field with
    structure, so the blend is not dominated by one source."""
    g = np.random.default_rng(seed)
    z = ndimage.gaussian_filter(g.random(shape), 6.0)
    z = (z - z.min()) / (np.ptp(z) + 1e-12)
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    z = 0.6 * z + 0.4 * (0.5 + 0.5 * np.sin(xx / 23.0) * np.cos(yy / 31.0))
    return np.clip(np.round(255 * z), 0, 255).astype(np.uint8)


GAUSS5 = np.array([[1, 4, 6, 4, 1],
                   [4, 16, 24, 16, 4],
                   [6, 24, 36, 24, 6],
                   [4, 16, 24, 16, 4],
                   [1, 4, 6, 4, 1]], dtype=np.int64)


# ---------------------------------------------------------------------------
# kernels
# ---------------------------------------------------------------------------

def blend(tab, X, Y, alpha=0.7):
    """out = alpha*X + (1-alpha)*Y with 8-bit alpha, using `tab` for products."""
    a = int(round(alpha * 255))
    return (tab[X, a] + tab[Y, 255 - a]) // 255


def smooth(tab, X):
    k = GAUSS5
    H, W = X.shape
    acc = np.zeros((H, W), dtype=np.int64)
    P = np.pad(X, 2, mode="reflect")
    for dy in range(5):
        for dx in range(5):
            acc += tab[P[dy:dy + H, dx:dx + W], k[dy, dx]]
    return acc // int(k.sum())


# ---------------------------------------------------------------------------
# 16-bit kernels: both operands span the multiplier's full design range, so the
# comparison is not confounded by operand placement.  `mul` is any callable
# taking two flat uint32 arrays and returning the approximate products.
# ---------------------------------------------------------------------------

Q16 = 65535


def blend16(mul, X, Y, alpha=0.7):
    a = np.uint32(round(alpha * Q16))
    b = np.uint32(Q16 - int(a))
    x = (X.astype(np.uint32) * 257).ravel()
    y = (Y.astype(np.uint32) * 257).ravel()
    n = len(x)
    p = mul(np.concatenate([x, y]),
            np.concatenate([np.full_like(x, a), np.full_like(y, b)]))
    return ((p[:n] + p[n:]) // (Q16 * 257)).reshape(X.shape)


def smooth16(mul, X):
    """5x5 Gaussian blur.  All 25 taps are batched into a single call so a
    Verilator-backed `mul` pays its start-up cost once."""
    k = GAUSS5
    ks = int(k.sum())
    H, W = X.shape
    P = np.pad(X, 2, mode="reflect").astype(np.uint32) * 257
    xs, ys = [], []
    for dy in range(5):
        for dx in range(5):
            c = np.uint32(int(k[dy, dx]) * (Q16 // ks))
            blk = P[dy:dy + H, dx:dx + W].ravel()
            xs.append(blk)
            ys.append(np.full_like(blk, c))
    p = mul(np.concatenate(xs), np.concatenate(ys))
    acc = p.reshape(25, H * W).sum(axis=0)
    return (acc // ((Q16 // ks) * ks * 257)).reshape(H, W)


def exact_mul(x, y):
    return x.astype(np.int64) * y.astype(np.int64)


def gemm(tree, K, n=128, seed=11, hi=1 << 16):
    g = np.random.default_rng(seed)
    A = g.integers(0, hi, (n, n), dtype=np.int64)
    B = g.integers(0, hi, (n, n), dtype=np.int64)
    Xi = np.repeat(A, n, axis=0).reshape(n, n, n)          # (i,k) broadcast
    Yi = np.tile(B.T, (n, 1)).reshape(n, n, n)
    prod = amul16(tree, K, Xi.ravel().astype(np.uint32),
                  Yi.ravel().astype(np.uint32)).reshape(n, n, n)
    Ca = prod.sum(axis=2)
    Ce = A @ B
    return float(np.linalg.norm(Ca - Ce) / np.linalg.norm(Ce))


def run(tree, K, do_gemm=True):
    X = load_image()
    Y = second_image(X.shape)
    tab = product_table(tree, K, 8)
    ex = np.arange(256, dtype=np.int64)[:, None] * np.arange(256)[None, :]

    out_a = blend(tab, X, Y)
    ref_a = blend(ex, X, Y)
    out_s = smooth(tab, X)
    ref_s = smooth(ex, X)
    r = dict(
        blend_psnr=psnr(ref_a, np.clip(out_a, 0, 255)),
        blend_ssim=ssim(ref_a, np.clip(out_a, 0, 255)),
        smooth_psnr=psnr(ref_s, np.clip(out_s, 0, 255)),
        smooth_ssim=ssim(ref_s, np.clip(out_s, 0, 255)),
        img_shape=list(X.shape),
    )
    if do_gemm:
        r["gemm_rel_fro"] = gemm(tree, K)
    return r
