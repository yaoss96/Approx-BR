"""Run the blur engines of every batch on the ZCU104 (board_blur.py) through
the board's Jupyter server, and fetch the results and the output images into
results/tcad/fpga/blur_board/b<batch>/; with --power, measure their power
instead (board_power.py: results and PMBus samples); with --trace, the power
over time of one engine of a batch and of the same blur in software on the
processor (board_trace.py, blur_a53.c).

    set PYNQ_URL=http://<board>:9090 and PYNQ_PASSWORD
    python fpga/run_blur_board.py <dir of board_inputs.py's outputs> <batch> ...
    python fpga/run_blur_board.py --power <dir> <batch> ...
    python fpga/run_blur_board.py --trace <dir> <batch> <design id>
"""

from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import apps  # noqa: E402
import pynq_remote  # noqa: E402
import rtl  # noqa: E402
from run_board import REMOTE, ROOT  # noqa: E402


def main():
    mode = next((a for a in sys.argv[1:] if a in ("--power", "--trace")), "")
    args = [a for a in sys.argv[1:] if a != mode]
    script, outs = ("board_blur.py",
                    ("board_blur_results.json", "blur_images.npz"))
    extra, head = [], ""
    if mode == "--power":
        script, outs = ("board_power.py", ("board_power_results.json",
                                           "board_power_samples.npz"))
    if mode == "--trace":
        script, outs = ("board_trace.py", ("board_trace_results.json",
                                           "board_trace_samples.npz"))
        extra = [os.path.join(HERE, "blur_a53.c")]
        head = f"TRACE_DESIGN = {args.pop()!r}\n"
    inputs = args[0]
    pad = os.path.join(inputs, "blur_pad.npy")
    if not os.path.exists(pad):
        # the padding of apps.smooth16
        np.save(pad, np.pad(apps.load_tcad_image(), 2, mode="reflect")
                .astype(np.uint8))
    b = pynq_remote.Board()
    for batch in args[1:]:
        local = os.path.join(rtl.RES, "blur_board", f"b{batch}")
        remote = f"{REMOTE}/blur_b{batch}"
        b.mkdir(REMOTE)
        b.mkdir(remote)
        for f in [os.path.join(local, n) for n in
                  ("approx_le.bit", "approx_le.hwh", "board_design.json")] + \
                 [os.path.join(inputs, n) for n in
                  ("blur_pad.npy", "ref_blur.npy", "expected.json")] + extra:
            b.put(f, f"{remote}/{os.path.basename(f)}")
        with open(os.path.join(HERE, script), encoding="utf-8") as fh:
            code = (f"import os\nos.chdir({ROOT + '/' + remote!r})\n" + head
                    + fh.read())
        _, ok = b.run(code)
        if not ok:
            sys.exit(f"{script} failed on batch {batch}")
        for n in outs:
            b.get(f"{remote}/{n}", os.path.join(local, n))


if __name__ == "__main__":
    main()
