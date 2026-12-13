"""Run a list of jobs with bounded concurrency; restartable.

    python queue_runner.py jobs.json --parallel 3

jobs.json: [{"name": ..., "cmd": [...], "cwd": ..., "env": {...},
             "done": <file that exists when the job has finished>}, ...]
A job whose "done" file exists is skipped; each job logs to <logdir>/<name>.log.
"""
import json
import os
import subprocess
import sys
import time

jobs = json.load(open(sys.argv[1]))
par = int(sys.argv[sys.argv.index("--parallel") + 1]) if "--parallel" in sys.argv else 3
logdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "logs")
os.makedirs(logdir, exist_ok=True)
todo = [j for j in jobs if not os.path.exists(j["done"])]
print(f"{len(jobs)} jobs, {len(todo)} to run, {par} at a time", flush=True)
running = []
while todo or running:
    while todo and len(running) < par:
        j = todo.pop(0)
        env = dict(os.environ, **j.get("env", {}))
        log = open(os.path.join(logdir, j["name"] + ".log"), "w")
        p = subprocess.Popen(j["cmd"], cwd=j.get("cwd"), env=env, stdout=log,
                             stderr=subprocess.STDOUT)
        running.append((j, p, log, time.time()))
        print(f"[start] {j['name']}", flush=True)
    time.sleep(5)
    still = []
    for j, p, log, t0 in running:
        if p.poll() is None:
            still.append((j, p, log, t0))
        else:
            log.close()
            ok = p.returncode == 0 and os.path.exists(j["done"])
            print(f"[{'done' if ok else 'FAIL'}] {j['name']} "
                  f"({time.time() - t0:.0f}s, rc={p.returncode})", flush=True)
    running = still
print("all jobs finished", flush=True)
