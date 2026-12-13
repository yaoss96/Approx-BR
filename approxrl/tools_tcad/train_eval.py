"""Train one variant and evaluate it, in one process (Windows + WSL bridge).

    python train_eval.py <train.py args> --eval <run_eval.py args>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa: F401

argv = sys.argv[1:]
cut = argv.index("--eval")
targs, eargs = argv[:cut], argv[cut + 1:]

import train  # noqa: E402

a = train.get_args(targs)
if not os.path.exists(os.path.join(a.out, "model.pt")) or \
        not os.path.exists(os.path.join(a.out, "done.flag")):
    train.Trainer(a).run()
    open(os.path.join(a.out, "done.flag"), "w").close()

import run_eval  # noqa: E402

sys.argv = ["run_eval.py", "--run", a.out] + eargs
run_eval.main()
print("bridge:", winbridge.STATS, flush=True)
