"""Run approxrl/run_exhaustive.py on Windows (Yosys through WSL, GPU kernel)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_exhaustive
sys.argv = ["run_exhaustive.py"] + sys.argv[1:]
run_exhaustive.main()
