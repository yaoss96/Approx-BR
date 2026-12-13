"""Characterize every exact and approximate cell in ASAP7 (run through
in_asap7.py, which points ppa.CHAR_PATH at results/tcad/asap7)."""
import sys
sys.path.insert(0, r"C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools")
import winbridge  # noqa: F401
sys.path.insert(0, r"D:/0906论文工程备份/Approx-RL/approxrl")
import ppa
print(ppa.CHAR_PATH)
c = ppa.characterize(force=True)
print(len(c), "cells")
