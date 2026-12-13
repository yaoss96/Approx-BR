"""Run approxrl/run_opact.py on Windows with synthesis bridged to WSL."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_opact
sys.argv = ["run_opact.py"] + sys.argv[1:]
run_opact.main()
print("bridge:", winbridge.STATS, flush=True)
