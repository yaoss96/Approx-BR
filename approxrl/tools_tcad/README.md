# tools_tcad: the job scripts of the journal version, as run

These scripts drove the experiments of the journal version on our machine: a
Windows host with an NVIDIA GPU for the PPO updates and the exhaustive error
evaluation, and the EDA tools (Yosys, OpenROAD/OpenSTA, Verilator) in WSL on
the same host. They are kept as they were run, so their paths are those of
that machine; adapt `S` (the scratch directory) and `R` (this repository's
`approxrl/` directory) before reuse.

| files | role |
|---|---|
| `make_*_jobs.py`, `make_sim_post.py` | write a job queue (JSON) for one group of experiments |
| `queue_runner.py`, `queue_runner2.py`, `chain_*.sh` | run a queue with a bounded number of parallel jobs, and chain queues |
| `run_train.py`, `train_eval.py`, `*_win.py`, `winbridge.py`, `synth_worker.py`, `wslenv.sh` | Windows-side wrappers that call the scripts in `approxrl/` and run synthesis through WSL |
| `in_asap7.py`, `char_asap7.py`, `merge_lib.py`, `floor_asap7.py`, `transfer_asap7.py` | the ASAP7 experiments (cell characterization, merged Liberty file, floor, transfer); the ASAP7 library itself is not redistributed |
| `repair_fail.py`, `apps_lists*.py`, `glp_select*.py` | repair of the queries that fail exhaustive verification, design lists for the applications and the power simulation |
| `p0_exact.py`, `p0_trunc.py`, `wallace_rest.py`, `repro_ref.py` | exact references and the truncated Dadda/Wallace floor |
| `make_eval_pairs.py` | rebuilds the evaluation operand-pair files (not included because of their size) |
| `knuth_spread.py` | the Knuth estimates behind the design-space figure |
| `check_*.py`, `*_test.py`, `time_exh.py`, `profile_rollout.py` | consistency checks and timing |

The numbers, tables and figure data of the paper are produced from
`approxrl/results/` by `approxrl/gen_tcad.py` alone.
