"""WSL side of the Windows/WSL synthesis bridge.

    python3 synth_worker.py <job.json>

The job file holds the arguments of approxrl.synth.synth (the Verilog text is
read from a file next to it); the result dict is printed as one JSON line.
Work directories and the result cache live on the WSL file system, so a run
touches /mnt only to read the job and the approxrl sources.
"""
import json
import os
import sys

os.environ.setdefault("APRL_PDK", "/opt/statetune/orfs_ref/platforms/nangate45")
os.environ.setdefault("APRL_OPENROAD",
                      "/var/tmp/open3dbench/.contest/openroad-build/bin/openroad")
os.environ.setdefault("APRL_WORK", "/tmp/aprl_tcad_work")
os.environ.setdefault("APRL_CACHE", os.path.expanduser("~/.cache/aprl_tcad"))
SRC = os.environ.get("APRL_SRC", "/mnt/d/0906论文工程备份/Approx-RL/approxrl")
sys.path.insert(0, SRC)

import synth  # noqa: E402

job = json.load(open(sys.argv[1]))
v = open(job["verilog_file"], encoding="utf-8", errors="replace").read()
if job.get("mode") == "glpower":             # simulation-based power
    import glpower
    try:
        r = glpower.gate_level_power(
            v, job.get("top", "mult"), n=job.get("n", 16),
            nvec=job.get("nvec", 2000), incdirs=tuple(job.get("incdirs") or ()),
            operand_bits=job.get("operand_bits"))
        print("APRL_JSON " + json.dumps(r))
    except Exception as e:
        print("APRL_ERR " + json.dumps(str(e)[-2000:]))
    sys.exit(0)
if job.get("mode") == "aig":                 # and-inverter graph for exhaustive
    import exhaustive
    try:
        aag, amap = exhaustive.aig_from_verilog(v, job.get("top", "mult"),
                                                tuple(job.get("incdirs") or ()))
        print("APRL_JSON " + json.dumps(dict(aag=aag, map=amap)))
    except Exception as e:
        print("APRL_ERR " + json.dumps(str(e)[-2000:]))
    sys.exit(0)
kw = {k: job[k] for k in ("top", "tag", "use_cache", "target_ps", "period_ns",
                          "clk_port") if k in job}
if job.get("incdirs"):
    kw["incdirs"] = tuple(job["incdirs"])
if job.get("lib"):                      # alternative technology (e.g. ASAP7)
    # the cache key does not include the library, so keep a separate cache
    synth.LIB = job["lib"]
    synth.TECH_LEF = job.get("tech_lef", synth.TECH_LEF)
    synth.CELL_LEF = job.get("cell_lef", synth.CELL_LEF)
    synth.CACHE = synth.CACHE + "_" + job.get("lib_tag", "alt")
    os.makedirs(synth.CACHE, exist_ok=True)
try:
    r = synth.synth(v, **kw)
    if job.get("time_scale"):           # library time unit -> ns (ASAP7: ps)
        r = dict(r, delay=r["delay"] * job["time_scale"])
        r["adp"] = r["area"] * r["delay"]
        r["pdp"] = r.get("p_total", 0.0) * r["delay"] * 1e3
    print("APRL_JSON " + json.dumps(r))
except Exception as e:                   # report, do not hang the caller
    print("APRL_ERR " + json.dumps(str(e)[-2000:]))
