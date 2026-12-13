"""Exit status 0 when every job of a queue file has its "done" file.

    python all_done.py queue.json [queue2.json ...]
"""
import json
import os
import sys

missing = [j["name"] for q in sys.argv[1:] for j in json.load(open(q))
           if not os.path.exists(j["done"])]
if missing:
    print("waiting for", " ".join(missing))
sys.exit(1 if missing else 0)
