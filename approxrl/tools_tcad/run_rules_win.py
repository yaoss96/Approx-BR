import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import torch
torch.set_num_threads(1)
import run_rules
sys.argv = ["run_rules.py"] + sys.argv[1:]
run_rules.main()
