#!/bin/bash
# Post-processing of the final main runs once all three have finished.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "all jobs finished" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/s08_main.log" 2>/dev/null; do sleep 120; done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner2.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/s08_post.json" --parallel 1 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/s08_post.log" 2>&1
echo "chain s08_post done" >> runs/tcad/chain_post.log
