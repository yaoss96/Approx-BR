#!/bin/bash
# Application quality of the simulated-mask designs, after their power runs.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "all jobs finished" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_post_a.log" 2>/dev/null; do sleep 120; done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/apps_lists3.py" > runs/tcad/apps3.log 2>&1
echo "chain sim_apps done" >> runs/tcad/chain_post.log
