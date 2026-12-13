#!/bin/bash
# Second runner of the ASAP7 queue, once the second-round queue (ablations)
# has finished, so that at most four of our jobs run at a time.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "all jobs finished" "$Q/tcad2.log" 2>/dev/null; do sleep 120; done
date
python -u "$S/tcad/tools/queue_runner2.py" "$Q/asap7.json" --parallel 1 > "$Q/asap7_b.log" 2>&1
date
echo "chain asap7_b done"
