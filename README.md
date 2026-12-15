# Approx-BR

**Amortized design space exploration of approximate multipliers via
budget-conditioned reinforcement learning.**

Code, trained policies, generated designs and measurements of the manuscript
"Approx-BR: Amortized Design Space Exploration of Approximate Multipliers
via Budget-Conditioned Reinforcement Learning". Given a mean relative error
distance (MRED) budget and an area-delay or power-delay preference, one
budget-conditioned policy builds the compressor tree of a 16x16 approximate
multiplier, and every answer is verified on all 2^32 operand pairs. An
earlier version of this code is at https://github.com/yaoss96/Approx-RL.

* a column-wise constrained MDP over exact cells, approximate 2:2, 3:2 and
  4:2 cells and partial-product truncation;
* a feasibility mask that simulates the partial design on importance-weighted
  operand pairs, and Lagrangian PPO with a budget-conditioned multiplier;
* a three-tier evaluator that synthesizes only a few percent of the training
  episodes;
* baselines built in the same environment and measured in the same
  open-source flow, with exhaustive error and simulated power.

## Layout

```
approxrl/                implementation: environment, policy, training,
                         evaluation, baselines, error and power measurement
approxrl/results/tcad/   measurements of the journal version (exhaustive
                         error, synthesis, simulated power) of every design
approxrl/runs/tcad/      trained policies, training logs, generated netlists
approxrl/tools_tcad/     job scripts as run on our machine (see its README)
approxrl/opact_orig/     how OPACT was run with its authors' code
                         (driver and patches only, see its README)
approxrl/results/*.json, approxrl/runs/{main,abl-*}   the conference version
```

## Numbers, tables and figure data

```bash
cd approxrl && python gen_tcad.py
```

reads `results/tcad/` and `runs/tcad/` and writes every number (as LaTeX
macros), table and plot data file of the manuscript to `paper/tcad/data/`.

## Running the experiments

The toolchain is that of `approxrl/README.md` (Yosys and ABC, OpenROAD with
OpenSTA, Verilator, the Nangate45 library), plus PyTorch with a CUDA GPU for
the PPO updates and the exhaustive error evaluation, and a C compiler for
`exhaustive.py`. Every run of the manuscript is defined in
`approxrl/tools_tcad/make_*_jobs.py`: the main policies (simulated mask,
slack 0.8, three seeds) in `make_s08_jobs.py` for their first 5120 episodes
and in `make_cont_jobs.py` for the next 5120, queried with
`run_eval.py --query-mult 1.25 --topk 8`; the baselines in `run_rules.py`,
`run_search.py`, `run_evoapprox.py`, `run_p0.py` and `approxrl/opact_orig/`;
exhaustive error, repair and simulated power in `run_exhaustive.py`,
`run_repair.py` and `run_glpower.py`.

## Applications and the FPGA (ZCU104)

The application section of the manuscript runs both image kernels with every
design on the central 512 columns of scikit-image's coffee photograph
(`apps.load_tcad_image`), and implements the 5x5 blur as an FPGA engine with
the multiplier of each design of the budget table (`fpga/blur_engine.v`) on
the XCZU7EV of a ZCU104 board with Vivado 2024.2, run under PYNQ; the results
are in `approxrl/results/tcad/fpga/`.

```bash
cd approxrl
python run_apps_tcad.py <lists>             # PSNR of the blend and the blur
python fpga/select_designs.py               # the designs of the budget table
python fpga/board_inputs.py <dir>           # test image, expected digests
python fpga/sim_blur.py <work dir> <id>     # simulation against the AIG
python fpga/run_blur_ooc.py <work dir> 4 0 1 2 3 4 5 6 7   # LUTs, Fmax
python fpga/run_blur_ooc.py merge
python fpga/run_blur_ooc.py slices <work dir>              # slices (not in the manuscript)
python fpga/build_sys.py <work dir> 4 200 --blur <k>       # board designs 0..3
PYNQ_URL=http://<board>:9090 PYNQ_PASSWORD=<password> \
    python fpga/run_blur_board.py <dir> 0 1 2 3            # run on the board
PYNQ_URL=http://<board>:9090 PYNQ_PASSWORD=<password> \
    python fpga/run_blur_board.py --trace <dir> 3 d66      # power trace: engine vs A53
PYNQ_URL=http://<board>:9090 PYNQ_PASSWORD=<password> \
    python fpga/run_blur_board.py --power <dir> 0 1 2 3    # power of every engine (not in the manuscript)
```

The power is that of the board's 0.85 V core rail VCCINT, which feeds both the
programmable logic and the processor's cores, from the PMBus telemetry of its
regulator (output voltage times current). `fpga/board_trace.py` traces it
while the engine of the policy's design at 10% and the same blur in software
on the A53 cores (`fpga/blur_a53.c`, compiled on the board with gcc -O3) each
blur the test image 100 times, with 0.5 s of sleep before and after;
`fpga/board_power.py` measures every engine over 1000 images in a row.

Two earlier studies are kept for reference, not in the manuscript: each
multiplier alone on the FPGA (`fpga/run_ooc.py`), and in a multiply-accumulate
element on the board (`pe_top.v`, `build_sys.py` without `--blur`,
`run_board.py`; its results were taken on matplotlib's `grace_hopper.jpg`,
`apps.load_image`). `blur_pe.py` synthesizes the blur as a datapath in the
standard-cell flow above (the 25 multipliers and the adder tree of one output
pixel; `results/tcad/blur_pe.json`), also not in the manuscript.

Vivado needs ASCII paths, and the board design a short one. The netlists of
the AM-Lib designs are not included (see below); `select_designs.py` writes
them when the library is present.

## Third-party inputs, not redistributed here

| what | source |
|---|---|
| Nangate45 Liberty | OpenROAD-flow-scripts (`APRL_PDK`, see `approxrl/README.md`) |
| AM-Lib, MulApprox | see `approxrl/README.md` |
| EvoApproxLib 16-bit multipliers | https://github.com/ehw-fit/evoapproxlib (`run_evoapprox.py <dir with mul16u_*.v>`) |
| OPACT code and Gurobi | https://github.com/FCHXWH/ApproximateMult and https://github.com/FCHXWH/ApproxMULT_MyHDL; Gurobi needs its own licence (see `approxrl/opact_orig/README.md`) |
| ASAP7 Liberty | the ASAP7 PDK (only for the ASAP7 experiments) |

The evaluation operand-pair files (`tools_tcad/make_eval_pairs.py` rebuilds
them) and the synthesis caches are not included because of their size.

## Licence

MIT, see `LICENSE`. The third-party code and libraries above keep their own
terms.
