"""Windows side of the Windows/WSL synthesis bridge.

Import this module before anything that calls approxrl.synth.synth.  It
replaces synth.synth with a function that hands the job to synth_worker.py in
WSL through a short-lived wsl.exe process, so that training and simulation run
in Windows Python while Yosys/OpenROAD run in WSL.  Results are cached on the
WSL side (same keys as synth.py), and a small local cache avoids even the
wsl.exe call for repeated designs.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"D:\0906论文工程备份\Approx-RL\approxrl"
sys.path.insert(0, SRC)
# synth.py creates its work and cache directories on import; keep them here
os.environ.setdefault("APRL_WORK", os.path.join(os.path.dirname(HERE), "winwork"))
os.environ.setdefault("APRL_CACHE", os.path.join(os.path.dirname(HERE), "winwork"))

import synth  # noqa: E402

JOBDIR = os.path.join(os.path.dirname(HERE), "jobs")
LOCAL_CACHE = os.path.join(os.path.dirname(HERE), "synth_cache_win")
os.makedirs(JOBDIR, exist_ok=True)
os.makedirs(LOCAL_CACHE, exist_ok=True)

STATS = dict(calls=0, cached=0, seconds=0.0, failures=0)


def wslpath(p):
    p = os.path.abspath(p).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def remote_synth(verilog, top="mult", tag=None, use_cache=True, target_ps=None,
                 period_ns=None, incdirs=(), clk_port=None, lib=None,
                 lib_tag=None, tech_lef=None, cell_lef=None, retries=3):
    # another technology for the whole process: APRL_ALT_LIB (a Liberty file
    # in WSL), APRL_ALT_TAG, APRL_ALT_TECH_LEF, APRL_ALT_CELL_LEF,
    # APRL_ALT_TARGET_PS and APRL_ALT_TIME_SCALE (library time unit in ns)
    scale = None
    if lib is None and os.environ.get("APRL_ALT_LIB"):
        lib = os.environ["APRL_ALT_LIB"]
        lib_tag = os.environ.get("APRL_ALT_TAG", "alt")
        tech_lef = os.environ.get("APRL_ALT_TECH_LEF")
        cell_lef = os.environ.get("APRL_ALT_CELL_LEF")
        if target_ps is None and os.environ.get("APRL_ALT_TARGET_PS"):
            target_ps = int(os.environ["APRL_ALT_TARGET_PS"])
        if os.environ.get("APRL_ALT_TIME_SCALE"):
            scale = float(os.environ["APRL_ALT_TIME_SCALE"])
        # the clock of the vectorless power report, in library time units
        if period_ns is None and os.environ.get("APRL_ALT_PERIOD"):
            period_ns = float(os.environ["APRL_ALT_PERIOD"])
    job = dict(top=top, tag=tag, use_cache=use_cache, target_ps=target_ps,
               period_ns=period_ns, clk_port=clk_port,
               incdirs=[wslpath(d) for d in incdirs])
    if lib:
        job.update(lib=lib, lib_tag=lib_tag or "alt", tech_lef=tech_lef,
                   cell_lef=cell_lef)
    if scale:
        job["time_scale"] = scale
    key = hashlib.sha1((verilog + json.dumps(job, sort_keys=True)
                        + "|w1").encode()).hexdigest()
    cpath = os.path.join(LOCAL_CACHE, key + ".json")
    if use_cache and os.path.exists(cpath):
        STATS["cached"] += 1
        with open(cpath) as f:
            return json.load(f)
    fd, vfile = tempfile.mkstemp(suffix=".v", dir=JOBDIR)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(verilog)
    job["verilog_file"] = wslpath(vfile)
    jfile = vfile[:-2] + ".json"
    with open(jfile, "w") as f:
        json.dump(job, f)
    worker = wslpath(os.path.join(HERE, "synth_worker.py"))
    t0 = time.time()
    err = None
    try:
        for attempt in range(retries):
            p = subprocess.run(["wsl.exe", "-e", "python3", worker,
                                wslpath(jfile)],
                               capture_output=True, timeout=1800)
            out = p.stdout.decode("utf-8", "replace")
            for line in out.splitlines():
                if line.startswith("APRL_JSON "):
                    r = json.loads(line[10:])
                    STATS["calls"] += 1
                    STATS["seconds"] += time.time() - t0
                    with open(cpath, "w") as f:
                        json.dump(r, f)
                    return r
                if line.startswith("APRL_ERR "):
                    err = json.loads(line[9:])
            err = err or (out[-500:] + p.stderr.decode("utf-16-le", "replace")[-500:])
            time.sleep(5 * (attempt + 1))     # WSL hiccup: back off, retry
        STATS["failures"] += 1
        raise synth.SynthError(f"remote synthesis failed: {err}")
    finally:
        for p_ in (vfile, jfile):
            try:
                os.remove(p_)
            except OSError:
                pass


def remote_aig(verilog, top="mult", incdirs=()):
    """exhaustive.aig_from_verilog through WSL's Yosys, cached locally."""
    job = dict(mode="aig", top=top, incdirs=[wslpath(d) for d in incdirs])
    key = hashlib.sha1((verilog + json.dumps(job, sort_keys=True)
                        + "|aig1").encode()).hexdigest()
    cpath = os.path.join(LOCAL_CACHE, key + ".aig.json")
    if os.path.exists(cpath):
        with open(cpath) as f:
            r = json.load(f)
        return r["aag"], r["map"]
    fd, vfile = tempfile.mkstemp(suffix=".v", dir=JOBDIR)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(verilog)
    job["verilog_file"] = wslpath(vfile)
    jfile = vfile[:-2] + ".json"
    with open(jfile, "w") as f:
        json.dump(job, f)
    worker = wslpath(os.path.join(HERE, "synth_worker.py"))
    try:
        for attempt in range(3):
            p = subprocess.run(["wsl.exe", "-e", "python3", worker,
                                wslpath(jfile)], capture_output=True,
                               timeout=1800)
            for line in p.stdout.decode("utf-8", "replace").splitlines():
                if line.startswith("APRL_JSON "):
                    r = json.loads(line[10:])
                    with open(cpath, "w") as f:
                        json.dump(r, f)
                    return r["aag"], r["map"]
                if line.startswith("APRL_ERR "):
                    raise RuntimeError(json.loads(line[9:]))
            time.sleep(5 * (attempt + 1))
        raise RuntimeError("remote AIG generation failed")
    finally:
        for p_ in (vfile, jfile):
            try:
                os.remove(p_)
            except OSError:
                pass


def remote_glpower(verilog, top="mult", n=16, nvec=2000, incdirs=(),
                   operand_bits=None):
    """glpower.gate_level_power through WSL, cached locally."""
    job = dict(mode="glpower", top=top, n=n, nvec=nvec,
               incdirs=[wslpath(d) for d in incdirs], operand_bits=operand_bits)
    key = hashlib.sha1((verilog + json.dumps(job, sort_keys=True)
                        + "|glp1").encode()).hexdigest()
    cpath = os.path.join(LOCAL_CACHE, key + ".glp.json")
    if os.path.exists(cpath):
        with open(cpath) as f:
            return json.load(f)
    fd, vfile = tempfile.mkstemp(suffix=".v", dir=JOBDIR)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(verilog)
    job["verilog_file"] = wslpath(vfile)
    jfile = vfile[:-2] + ".json"
    with open(jfile, "w") as f:
        json.dump(job, f)
    worker = wslpath(os.path.join(HERE, "synth_worker.py"))
    try:
        for attempt in range(3):
            p = subprocess.run(["wsl.exe", "-e", "python3", worker,
                                wslpath(jfile)], capture_output=True,
                               timeout=3600)
            for line in p.stdout.decode("utf-8", "replace").splitlines():
                if line.startswith("APRL_JSON "):
                    r = json.loads(line[10:])
                    with open(cpath, "w") as f:
                        json.dump(r, f)
                    return r
                if line.startswith("APRL_ERR "):
                    raise RuntimeError(json.loads(line[9:]))
            time.sleep(5 * (attempt + 1))
        raise RuntimeError("remote gate-level power failed")
    finally:
        for p_ in (vfile, jfile):
            try:
                os.remove(p_)
            except OSError:
                pass


synth.synth = remote_synth
import exhaustive  # noqa: E402
exhaustive.aig_from_verilog = remote_aig
exhaustive.BUILD = os.path.join(os.path.dirname(HERE), "exh_build")
