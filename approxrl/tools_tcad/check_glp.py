import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winbridge
v = open(sys.argv[1]).read()
t0 = time.time()
r = winbridge.remote_glpower(v)
print("%.0fs" % (time.time() - t0), json.dumps({k: {q: round(x * 1e3, 4) for q, x in d.items()} for k, d in r.items()}))
