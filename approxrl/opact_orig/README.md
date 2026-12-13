# OPACT baseline, run with the authors' code

The OPACT baseline of the paper (W. Xiao, C. Zhuo, W. Qian, DATE 2022) is run
with the authors' released code, not a reimplementation:

- optimizer: <https://github.com/FCHXWH/ApproximateMult> (C++, Gurobi C++ API, jsoncpp 1.9.4)
- Verilog generator: <https://github.com/FCHXWH/ApproxMULT_MyHDL> (Python, MyHDL)

Neither repository has a license, so this directory holds only our driver and
two small patches; download the repositories yourself.  We used Gurobi 10.0.1
(the paper used Gurobi 9) on Windows with MinGW g++ 13.2 and MyHDL 0.11.52.

## Changes to the released code

1. `main.patch`: the configuration (`MULT_SIZE`, `stages_num`, `Opt_Mode`,
   the bound, the time limit and the generator's path) is read from the
   command line instead of constants in `main.cpp`, and the final
   `system("pause")` is removed.  `EP_Approx` is set to 0, the exact output
   probabilities and MED expressions of the paper: the released default (2)
   reads fitted coefficients (`model_*.sol`) that are not in the repository.
2. `wireConnect.patch`: `struct column_sol_t_(...)` constructors, which MSVC
   accepts and g++ rejects, become `column_sol_t_(...)`.
3. The generator's own switch `#Stage.reverse();` in `Interface.py`
   (`ParseJson`) is enabled in each run's copy (`run_orig.py`): the released
   C++ writes the columns of a stage most significant first, the generator
   reads them least significant first (the example JSON shipped with the
   generator is least significant first).  Without it MyHDL stops with
   "Signal has multiple drivers".  With it, an 8-bit design generated from our
   build is identical in error (MED 282.6, MRED 1.652%) to the one generated
   from the authors' published JSON.

The time limit of the connection-order program is the paper's 600 s (the
released `main.cpp` sets 1200 s); the allocation ILP has no time limit in the
released code, so `run_orig.py` stops a run after 4 x 600 + 600 = 3000 s.  In
the paper's sweep this happened once (16 bits, 6 stages, bound 5623: the
allocation ILP was at a 0.03% gap; a rerun stood at the same gap after
30 min); its record is marked `"returncode": "timeout"` and counts as a run
without a design.

## Running

    OPACT_SRC=<downloads> GUROBI_HOME=C:/gurobi1001/win64 bash build.sh
    set GRB_LICENSE_FILE=...\gurobi.lic
    set OPACT_SRC=<downloads>
    set OPACT_PYTHON_DIR=<python with MyHDL>\Scripts
    python run_orig.py sweep16 16 4,5,6 0 1000,3162,10000,31623,100000,316228,1000000,3162278,10000000,31622777 600 --threads 4 --parallel 3
    python run_orig.py sweep16b 16 4,5,6 0 100,316,1778,5623,17783,56234,177828,562341,1778279,5623413,17782794 600 --threads 4 --parallel 3
    python collect_opact_orig.py sweep16 sweep16b

`collect_opact_orig.py` synthesizes every generated design twice, as
generated (with the authors' Kogge-Stone adder) and with the final adder of
the other families (`opact_adder.py`; the error is identical, checked on all
operand pairs by `gen_tcad.py`), and writes `results/tcad/opact_orig.json` and
`results/tcad/opact_orig_designs/`.  Then, as for the other families:

    python run_exhaustive.py rows results/tcad/opact_orig.json@results/tcad/opact_orig_designs
    python run_glpower.py rows results/tcad/opact_orig.json@results/tcad/opact_orig_designs

`run_opact.py` in the parent directory is our earlier reimplementation of the
allocation ILP over our cells, extended with truncation and a compensation
constant; the paper compares it with the policy head to head only.
