#!/bin/bash
# Application quality of the rule designs, after the simulated-mask designs.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "chain sim_apps done" runs/tcad/chain_post.log 2>/dev/null; do sleep 120; done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/apps_lists4.py" > runs/tcad/apps4.log 2>&1
echo "chain rules_apps done" >> runs/tcad/chain_post.log
