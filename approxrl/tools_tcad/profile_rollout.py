import cProfile, pstats, os, sys, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge  # noqa
import train
args = train.get_args(["--episodes", "32", "--ep-per-iter", "32", "--nenv", "16",
                       "--synth-prob", "0", "--threads", "4", "--ref", "dadda",
                       "--out", sys.argv[1]])
tr = train.Trainer(args)
pr = cProfile.Profile(); pr.enable()
buf, stats = tr.collect(32)
pr.disable()
s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(22); print(s.getvalue()[:6000])
