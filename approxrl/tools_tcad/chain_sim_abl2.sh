#!/bin/bash
# After every simulated-mask ablation has its result: follow-up queries, then
# the exhaustive pass.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until python -c "
import json, os, sys
jobs = json.load(open(r'C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl.json'))
sys.exit(0 if all(os.path.exists(j['done']) for j in jobs) else 1)"; do sleep 120; done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner2.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl_post.json" --parallel 1 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl_post.log" 2>&1
echo "chain sim_abl done" >> runs/tcad/chain_post.log
