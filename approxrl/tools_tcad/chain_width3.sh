#!/bin/bash
# The width-transfer queue, one job at a time, once every job of the
# continued-training queue is done.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until python "$S/tcad/tools/all_done.py" "$Q/cont.json" > /dev/null; do sleep 120; done
date
python -u "$S/tcad/tools/queue_runner2.py" "$Q/width2.json" --parallel 1 > "$Q/width2.log" 2>&1
date
echo "chain width3 done"
