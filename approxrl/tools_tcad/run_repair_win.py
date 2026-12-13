"""Run approxrl/run_repair.py on Windows (GPU verification, WSL synthesis)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_repair
sys.argv = ["run_repair.py"] + sys.argv[1:]
run_repair.main()
