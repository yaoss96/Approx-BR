"""Run approxrl/run_search.py on Windows with synthesis bridged to WSL."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import torch
torch.set_num_threads(2)
import run_search
sys.argv = ["run_search.py"] + sys.argv[1:]
run_search.main()
print("bridge:", winbridge.STATS, flush=True)
