import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_evoapprox
sys.argv = ["run_evoapprox.py"] + sys.argv[1:]
run_evoapprox.main()
