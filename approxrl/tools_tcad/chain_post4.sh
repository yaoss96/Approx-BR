#!/bin/bash
# Once every job of the continued-training queue is done (both query sets,
# exhaustive passes): repair the queries without a candidate that meets the
# budget, then simulate power and run the applications of the main policies.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
T="$S/tcad/tools"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until python "$T/all_done.py" "$Q/cont.json" > /dev/null; do sleep 120; done
date
python -u "$T/repair_fail.py" "sim08c_s{}" m125k8 > "$Q/post4_repair.log" 2>&1
echo "repair rc=$?"; date
ARGS=$(python "$T/glp_select.py" "sim08c_s{}" m125k8)
echo "glp rows: $ARGS"
python -u "$T/run_glp_win.py" rows $ARGS > "$Q/post4_glp.log" 2>&1
echo "glp rc=$?"; date
python -u "$T/apps_lists_topk.py" "sim08c_s{}" m125k8 > "$Q/post4_apps.log" 2>&1
echo "apps rc=$?"; date
echo "chain post4 done"
