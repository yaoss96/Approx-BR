#!/bin/bash
# Follow-up experiments: training and queries on two runners, then the
# exhaustive and power passes once every one of those jobs is done.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
python -u "$S/tcad/tools/queue_runner2.py" "$Q/extra.json" --parallel 2 > "$Q/extra.log" 2>&1
python -u "$S/tcad/tools/queue_runner2.py" "$Q/extra_post.json" --parallel 1 > "$Q/extra_post.log" 2>&1
echo "chain extra done" >> runs/tcad/chain_post.log
