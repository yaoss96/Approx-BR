#!/bin/bash
# The back-to-back timing of the policy and the GA (chain_timing.sh) in the
# slot of the width-transfer runner, once that queue is done.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
W3="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/tasks/bl60rvscv.output"
until grep -q "chain width3 done" "$W3" 2>/dev/null; do sleep 120; done
bash "$S/tcad/tools/chain_timing.sh" > "$S/tcad/queue/timing.log" 2>&1
echo "chain timing_after done"
