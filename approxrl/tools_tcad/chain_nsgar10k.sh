#!/bin/bash
# NSGA-II with 10240 evaluations (seeded, then unseeded), one job at a time,
# once the repair / power / applications chain of the main policies is done.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
P4="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/tasks/bl30aksku.output"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "chain post4 done" "$P4" 2>/dev/null; do sleep 120; done
date
python -u "$S/tcad/tools/queue_runner2.py" "$Q/nsgar10k.json" --parallel 1 > "$Q/nsgar10k.log" 2>&1
date
echo "chain nsgar10k done"
