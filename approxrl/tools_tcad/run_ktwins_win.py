"""Run approxrl/run_ktwins.py on Windows (synthesis through WSL)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_ktwins
sys.argv = ["run_ktwins.py"] + sys.argv[1:]
run_ktwins.main()
