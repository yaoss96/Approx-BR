"""Run a list of jobs with bounded concurrency; several runners may share it.

    python queue_runner2.py jobs.json --parallel 2

Like queue_runner.py, but a job is claimed by creating <logdir>/<name>.claim
(exclusively) right before it starts, and its "done" file is checked again at
that moment, so runners started at different times never run a job twice.
"""
import json
import os
import subprocess
import sys
import time

jobs = json.load(open(sys.argv[1]))
par = int(sys.argv[sys.argv.index("--parallel") + 1]) if "--parallel" in sys.argv else 2
logdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "logs")
os.makedirs(logdir, exist_ok=True)


def claim(j):
    if os.path.exists(j["done"]):
        return False
    try:
        fd = os.open(os.path.join(logdir, j["name"] + ".claim"),
                     os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
        return True
    except FileExistsError:
        return False


todo = list(jobs)
print(f"{len(jobs)} jobs, {par} at a time", flush=True)
running = []
while todo or running:
    while todo and len(running) < par:
        j = todo.pop(0)
        if not claim(j):
            continue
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
