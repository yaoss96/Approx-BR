#!/bin/bash
# Run follow-up measurements once the jobs they would contend with have exited.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
T="$S/tcad/tools"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
alive() { tasklist //FI "PID eq $1" 2>/dev/null | grep -q " $1 "; }
wait_pid() { while alive "$1"; do sleep 30; done; }
case "$1" in
glp)   # after the library power run: EvoApproxLib, then the rule designs
  wait_pid 48220
  python -u "$T/run_glp_win.py" rows "results/tcad/evoapprox.json@runs/tcad/evoapprox_designs" > runs/tcad/glp_evo.log 2>&1
  python -u "$T/run_glp_win.py" rows "results/tcad/rules.json" > runs/tcad/glp_rules.log 2>&1
  ;;
glprl) # after the RL power run: the repaired RL designs
  wait_pid 58744
  python -u "$T/run_glp_win.py" rows "results/tcad/rl_s0_verified.json@runs/tcad/main_s0/designs" "results/tcad/rl_s1_verified.json@runs/tcad/main_s1/designs" "results/tcad/rl_s2_verified.json@runs/tcad/main_s2/designs" > runs/tcad/glp_rl_ver.log 2>&1
  ;;
apps)  # after the first application list
  wait_pid 4908
  python -u "$T/apps_lists2.py" > runs/tcad/apps2.log 2>&1
  ;;
esac
echo "chain $1 done" >> runs/tcad/chain_post.log
