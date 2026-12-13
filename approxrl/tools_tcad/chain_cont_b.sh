#!/bin/bash
# A second runner on the continued-training queue (the power--delay query
# sets), started once the rule-seeded NSGA-II queue has finished, so that at
# most four of our jobs run at a time.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "all jobs finished" "$Q/nsgar.log" 2>/dev/null; do sleep 60; done
date
python -u "$S/tcad/tools/queue_runner2.py" "$Q/cont.json" --parallel 1 > "$Q/cont_b.log" 2>&1
date
echo "chain cont_b done"
