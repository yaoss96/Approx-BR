#!/bin/bash
# Power simulation and applications of the main policies (continued runs),
# once the continued-training queue (both query sets, exhaustive passes)
# has finished.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
Q="$S/tcad/queue"
R="D:/0906论文工程备份/Approx-RL/approxrl"
cd "$R"
until grep -q "all jobs finished" "$Q/cont.log" 2>/dev/null; do sleep 120; done
date
ARGS=$(python "$S/tcad/tools/glp_select.py" "sim08c_s{}" m125k8)
echo "glp rows: $ARGS"
python -u "$S/tcad/tools/run_glp_win.py" rows $ARGS > "$Q/post3_glp.log" 2>&1
echo "glp rc=$?"; date
python -u "$S/tcad/tools/apps_lists_topk.py" "sim08c_s{}" m125k8 > "$Q/post3_apps.log" 2>&1
echo "apps rc=$?"; date
echo "chain post3 done"
