"""Run approxrl/train.py on Windows with synthesis bridged to WSL."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401  (patches synth.synth before train imports it)
import train
args = train.get_args(sys.argv[1:])
tr = train.Trainer(args)
tr.run()
print("bridge:", winbridge.STATS, flush=True)
