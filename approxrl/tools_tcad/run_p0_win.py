"""Run approxrl/run_p0.py on Windows (synthesis through WSL)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_p0
sys.argv = ["run_p0.py"] + sys.argv[1:]
run_p0.main()
