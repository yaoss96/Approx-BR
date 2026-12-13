#!/bin/bash
# OPACT reimplementation: ILP sweep, synthesis, exhaustive pass.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
T="$S/tcad/tools"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
date
python -u "$T/run_opact_win.py" --out results/tcad/opact.json --pairs "$S/tcad/pairs/pairs_eval.bin" --workers 2 > "$S/tcad/queue/opact.log" 2>&1 && \
python -u "$T/run_exh_win.py" rows results/tcad/opact.json@results/tcad/opact_designs > "$S/tcad/queue/opact_exh.log" 2>&1 && \
touch results/tcad/opact.flag
echo "rc=$?"; date
echo "chain opact done"
