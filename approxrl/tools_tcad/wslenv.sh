# Source me inside WSL: points approxrl/synth.py at the tools on this machine
# and keeps every work/cache file in the session scratchpad.
export APRL_PDK=/opt/statetune/orfs_ref/platforms/nangate45
export APRL_OPENROAD=/var/tmp/open3dbench/.contest/openroad-build/bin/openroad
export APRL_YOSYS=yosys
SCR=/mnt/c/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad
export APRL_WORK=/tmp/aprl_tcad_work
export APRL_CACHE=$SCR/wsl/cache
export APRL_SRC="/mnt/d/0906论文工程备份/Approx-RL/approxrl"
mkdir -p $APRL_WORK $APRL_CACHE
