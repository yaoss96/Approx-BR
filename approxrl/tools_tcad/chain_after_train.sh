#!/bin/bash
# Once the three main runs have finished training (they then evaluate), add a
# second ablation stream and the width study.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
for s in 0 1 2; do
  until grep -q "^done in" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/logs/sim-s$s.log" 2>/dev/null; do sleep 60; done
done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner2.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl.json" --parallel 1 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl_r2.log" 2>&1 &
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner2.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_extra.json" --parallel 1 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_extra.log" 2>&1 &
wait
echo "chain after_train done" >> runs/tcad/chain_post.log
