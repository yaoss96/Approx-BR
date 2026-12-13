#!/bin/bash
# The width-transfer queue, one job at a time, once the continued-training
# queue has finished.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "all jobs finished" "$Q/cont.log" 2>/dev/null; do sleep 120; done
python -u "$S/tcad/tools/queue_runner2.py" "$Q/width2.json" --parallel 1 > "$Q/width2.log" 2>&1
echo "chain width2 done"
