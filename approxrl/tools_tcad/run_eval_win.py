"""Run approxrl/run_eval.py on Windows with synthesis bridged to WSL."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_eval
sys.argv = ["run_eval.py"] + sys.argv[1:]
run_eval.main()
print("bridge:", winbridge.STATS, flush=True)
