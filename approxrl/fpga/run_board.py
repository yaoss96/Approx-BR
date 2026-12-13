"""Copy the board design (build_sys.py) and the inputs (board_inputs.py) to
the ZCU104, run board_app.py there through the board's Jupyter server, and
fetch board_results.json into results/tcad/fpga/board/.

    set PYNQ_URL=http://<board>:9090 and PYNQ_PASSWORD
    python fpga/run_board.py <dir of board_inputs.py's outputs>
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pynq_remote  # noqa: E402
import rtl  # noqa: E402

REMOTE = "approx_le"                        # under the Jupyter root
ROOT = "/home/xilinx/jupyter_notebooks"     # the Jupyter root of PYNQ images
BOARD = os.path.join(rtl.RES, "board")


def main():
    inputs = sys.argv[1]
    b = pynq_remote.Board()
    b.mkdir(REMOTE)
    files = [os.path.join(BOARD, f) for f in
             ("approx_le.bit", "approx_le.hwh", "board_design.json")]
    files += [os.path.join(inputs, f) for f in
              ("check.npy", "blend.npy", "blur.npy", "ref_blend.npy",
               "ref_blur.npy", "expected.json")]
    for f in files:
        b.put(f, f"{REMOTE}/{os.path.basename(f)}")
        print("copied", os.path.basename(f), flush=True)
    with open(os.path.join(HERE, "board_app.py"), encoding="utf-8") as fh:
        code = f"import os\nos.chdir({ROOT + '/' + REMOTE!r})\n" + fh.read()
    _, ok = b.run(code)
    if not ok:
        sys.exit("board_app.py failed")
    b.get(f"{REMOTE}/board_results.json",
          os.path.join(BOARD, "board_results.json"))


if __name__ == "__main__":
    main()
