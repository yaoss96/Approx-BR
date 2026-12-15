# Approx-RL — reproduction package

> This file documents the pipeline of the conference version (Approx-RL, CPU
> only, `run_all.sh`), on which the journal version (Approx-BR) builds. The
> journal version adds a GPU for the PPO updates and the exhaustive error
> evaluation; its runs, results and job scripts are described in the
> repository's root `README.md` and in `tools_tcad/README.md`.

Everything the paper reports is produced by the scripts in this directory from
open-source tools only. No step needs a commercial EDA licence.

## Toolchain

| role | tool | version used |
|---|---|---|
| logic synthesis / tech mapping | Yosys + ABC | 0.33 |
| standard-cell library | Nangate45 `NangateOpenCellLibrary_typical.lib` (from OpenROAD-flow-scripts) | 1.1 V, 25 °C |
| timing + power | OpenROAD (bundles OpenSTA) | built from source, see below |
| RTL simulation (baselines + cross-validation) | Verilator | 5.020 |
| RL / numerics | PyTorch (CPU), NumPy, SciPy | see `results/env.json` |

Training and all searches run on **CPU only**.

## Setup

```bash
sudo apt-get install -y yosys verilator iverilog build-essential python3-venv
python3 -m venv /opt/aprl/venv
/opt/aprl/venv/bin/pip install numpy scipy matplotlib
/opt/aprl/venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu

# Nangate45 from OpenROAD-flow-scripts
mkdir -p /opt/aprl/pdk/nangate45/lib
curl -sL -o /opt/aprl/pdk/nangate45/lib/NangateOpenCellLibrary_typical.lib \
  https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD-flow-scripts/master/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib

# OpenROAD
git clone --recursive https://github.com/The-OpenROAD-Project/OpenROAD.git
cd OpenROAD && sudo ./etc/DependencyInstaller.sh -all
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release -DBUILD_GUI=OFF -DBUILD_PYTHON=OFF && make -j$(nproc)
export PATH=$PWD/src:$PATH
```

## Running everything

```bash
./run_all.sh          # ~3-4 h on 8 cores; every stage is cached
```

or stage by stage:

```bash
python test_core.py          # correctness of cells / tree / simulator
python ppa.py                # characterise the 25 library cells in Nangate45
python validate.py           # Python simulator vs Verilator, on the emitted netlist
python run_baselines.py      # 67 published designs: error + PPA
python train.py --out runs/main
python run_eval.py  --run runs/main --search
python run_apps.py  --run runs/main
python figs.py               # tables + plot data into ../paper/data
```

## Determinism

* every RNG is seeded (`--seed`, default 0 for training, 7 for evaluation);
* all designs are measured on the **same** input-pair file
  (`/opt/aprl/pairs_eval.bin`, 2^22 pairs, seed 20260812) so error metrics are
  directly comparable;
* synthesis results are cached on a hash of the netlist plus flow settings, so
  re-running reproduces bit-identical numbers;
* raw measurements land in `results/*.json` and are the only input to `figs.py`.

## Measurement conventions

* **NMED** = E[|P̃ − A·B|] / (2^n − 1)^2 over all sampled pairs.
* **MRED** = E[|P̃ − A·B| / (A·B)] over pairs with A·B ≠ 0. Relative error is
  undefined at zero, and excluding those pairs is the standard convention; the
  identical rule is applied to our designs and to every baseline. This is not
  cosmetic: with a clamped denominator a logarithmic multiplier's measured MRED
  jumps from 3.3 % to 101 %.
* The **2n-bit CPA wraparound** is modelled. A compensation constant that drives
  a small product negative wraps to a huge value in real hardware, and a
  simulator that keeps arbitrary precision would report a tiny error where the
  circuit is catastrophically wrong.
* **Area / delay / power** come from the identical Yosys→ABC(-D 400 ps)→
  OpenROAD flow. Power is reported at a 2 ns period with 0.5 input activity /
  0.5 duty propagated by OpenSTA.
* **Two operand protocols.** About two thirds of the published designs implement
  *signed* arithmetic, so on full-range unsigned operands their MSB reads as a
  sign bit (NMED ≈ 0.5). *P1* (16-bit unsigned) admits the 20 designs that pass
  a MRED < 0.5 sanity check; *P2* (non-negative 15-bit operands, where signed
  and unsigned agree) admits 47 and is the harder comparison. Both are reported.
* **Application kernels run at 16 bits.** 8-bit data placed low in a 16-bit
  datapath is swamped by any compensation constant; placed high it makes every
  low-column truncation free. Either choice decides the ranking before the
  arithmetic does.

## What the measurements show

| protocol | baselines | ADP wins | PDP wins | area wins |
|---|---|---|---|---|
| P1 (16-bit unsigned) | 20 | 32/32 | 32/32 | 6/32 |
| P2 (15-bit non-negative) | 47 | 25/32 | 25/32 | 1/32 |

The win is delay-driven. On **area alone** aggressive row/column truncation
(BAM) is very hard to beat, because it deletes whole slices of the array; it
pays for that with a long carry chain, so the ranking inverts once delay or
energy enters the objective. The ablation study is deliberately reported as
compute-limited — see the note generated into `paper/data/narrative_abl.tex`.

## Layout

```
cells.py       cell library (2:2 / 3:2 / 4:2, exact + 22 approximate)
tree.py        PP matrix, tree construction, Verilog emission, error simulator
env.py         the compressor-tree MDP
policy.py      FiLM-conditioned Transformer policy + dual network
train.py       Lagrangian PPO with periodic synthesis calibration
ppa.py         structural PPA model + tier-3 calibrator
synth.py       Yosys + OpenROAD wrapper
vsim.py        Verilator harness (metrics + product tables)
baselines.py   AM-Lib / MulApprox design registry
search.py      GA and random-search baselines in our environment
apps.py        image / GEMM application kernels
validate.py    simulator cross-validation
figs.py        results -> LaTeX tables and plot data
```
