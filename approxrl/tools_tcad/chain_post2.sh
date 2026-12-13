#!/bin/bash
# Start the post-processing queue once the main queue runner has exited.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
while tasklist //FI "PID eq 10504" 2>/dev/null | grep -q " 10504 "; do sleep 60; done
python -u "$S/tcad/tools/queue_runner.py" "$S/tcad/queue/post2_jobs.json" --parallel 2 > "$S/tcad/queue/post2_runner.log" 2>&1
echo "chain post2 done" >> runs/tcad/chain_post.log
