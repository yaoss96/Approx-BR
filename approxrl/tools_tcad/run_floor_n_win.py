import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401
import run_floor_n
sys.argv = ["run_floor_n.py"] + sys.argv[1:]
run_floor_n.main()
