"""Run approxrl/run_glpower.py on Windows (simulation and STA in WSL)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge
import glpower
glpower.gate_level_power = winbridge.remote_glpower
import run_glpower
sys.argv = ["run_glpower.py"] + sys.argv[1:]
run_glpower.main()
