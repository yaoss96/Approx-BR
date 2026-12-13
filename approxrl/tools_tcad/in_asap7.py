"""Run a Windows-side script with every synthesis in ASAP7 (RVT, TT corner)
instead of Nangate45, and with the ASAP7 cell characterization.

    python in_asap7.py <script.py> [args...]

The variables are set here rather than in the shell because Git Bash rewrites
POSIX paths in the environment of Windows programs.  winbridge.remote_synth
reads APRL_ALT_*; ppa.py reads APRL_CHAR.  The merged library is built by
merge_lib.py (RVT TT SIMPLE, AO, OA and INVBUF, without ORFS's dont_use
cells); ABC gets a 50 ps target, which no multiplier meets, so every design
is mapped delay-first as in Nangate45, and STA's picoseconds become ns.
"""
import os
import runpy
import sys

ASAP7 = "/opt/statetune/orfs_ref/platforms/asap7"
os.environ.update(
    APRL_ALT_LIB="/var/tmp/aprl_asap7/asap7_rvt_tt.lib",
    APRL_ALT_TAG="asap7rvt",
    APRL_ALT_TECH_LEF=ASAP7 + "/lef/asap7_tech_1x_201209.lef",
    APRL_ALT_CELL_LEF=ASAP7 + "/lef/asap7sc7p5t_28_R_1x_220121a.lef",
    APRL_ALT_TARGET_PS="50",
    APRL_ALT_TIME_SCALE="0.001",
    APRL_ALT_PERIOD="2000",                  # the 2 ns clock of Nangate45, in ps
    APRL_TECH="asap7",
    APRL_CHAR=r"D:\0906论文工程备份\Approx-RL\approxrl\results\tcad\asap7"
              r"\cell_char_asap7.json",
)
# the final adder of the structural model (ppa.CPA_A, CPA_B: Nangate45 area
# and delay per output bit), rescaled by the exact full adder's ratios
try:
    import json
    new = json.load(open(os.environ["APRL_CHAR"]))["EX3:2"]
    old = json.load(open(r"D:\0906论文工程备份\Approx-RL\approxrl"
                         r"\cell_char.json"))["EX3:2"]
    os.environ["APRL_CPA_A"] = repr(2.30 * new["area"] / old["area"])
    os.environ["APRL_CPA_B"] = repr(0.0355 * new["delay"] / old["delay"])
except (OSError, KeyError):
    pass                                     # not characterized yet
script = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
runpy.run_path(script, run_name="__main__")
