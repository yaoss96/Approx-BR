import os, subprocess, sys
sys.path.insert(0, "/mnt/d/0906论文工程备份/Approx-RL/approxrl")
os.environ.setdefault("APRL_PDK", "/opt/statetune/orfs_ref/platforms/nangate45")
os.environ.setdefault("APRL_WORK", "/tmp/aprl_tcad_work")
os.environ.setdefault("APRL_CACHE", os.path.expanduser("~/.cache/aprl_tcad"))
import exhaustive as E
ddir = "/mnt/d/0906论文工程备份/Approx-RL/approxrl/runs/tcad"
for name in ["evoapprox_designs/mul16u_0ZG.v", "main_s0/designs/" + sorted(os.listdir(ddir + "/main_s0/designs"))[3]]:
    src = open(os.path.join(ddir, name)).read()
    aag, amap = E.aig_from_verilog(src)
    m2 = E.symbols_to_map(subprocess.run(
        ["bash", "-c", "true"], capture_output=True) and "" or "")
    # force the symbols path on the same design
    d = __import__("tempfile").mkdtemp()
    open(d + "/d.v", "w").write(src)
    open(d + "/a.ys", "w").write(E.AIG_YS.format(incs="", src=d + "/d.v", top="mult", mapf="X", out=d + "/a.aag").replace("-map X", "-symbols"))
    subprocess.run(["yosys", "-q", "-s", d + "/a.ys"], check=True)
    aag2 = open(d + "/a.aag").read()
    p1 = E.parse_aag(aag, amap, 16)
    p2 = E.parse_aag(aag2, E.symbols_to_map(aag2), 16)
    print(name, "identical" if p1 == p2 else "DIFFERENT", len(p1[1]), "gates")
src = open(ddir + "/evoapprox_designs/mul16u_4YJ.v").read()
aag, amap = E.aig_from_verilog(src)
inm, gates, outs = E.parse_aag(aag, amap, 16)
print("4YJ fallback ok:", len(inm), "inputs", len(gates), "gates", outs[:6])
