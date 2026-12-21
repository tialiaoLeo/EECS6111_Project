# EECS6111_Project

Simulator for **online non-preemptive scheduling with hidden job sizes** (EECS 6111 project, Liao & Shao).
The current problem definition is [docs/problem_definition.md](docs/problem_definition.md):

- `m` identical workers, fixed; jobs arrive online.
- Job `j` arrives at `r_j` with a **declared time limit** `u_j` (like a requested walltime). Its true size
  `p_j` is hidden, with `u_j / lam <= p_j <= u_j` for a known `lam >= 1`.
- Jobs run without interruption. Objective: minimize `sum_j C_j`, compared with the offline optimum.

## What we know so far

| question | answer | where |
| --- | --- | --- |
| best possible ratio (lower bound) | $\sqrt{\lambda}$, any number of machines | Ayalon and Cohen, arXiv:2610.32197 (2026) |
| our waiting rule `DelayedSLF(1/sqrt(lam))` | at most $1 + 2\sqrt{\lambda}$, any number of machines | [docs/notes/results_summary.md](docs/notes/results_summary.md) |
| same rule, worst case found in experiments | $1 + \sqrt{\lambda}$ (one machine) | `results/20261123-172154-alpha-sweep` |
| staggered rule `Staggered:half:1`, $m \ge 2$ | at most $4\sqrt{\lambda} + 1$ for even $m$, without knowing $\lambda$ | [summary](docs/notes/results_summary.md), [full proof](docs/notes/staggered_multi_machine_proof.md) |
| machines with different speeds | open | |

The earlier heterogeneous-speed model (thread `i` runs job `j` at speed `s_ij`) is still available with
`--model speeds` / `--grid speeds`.

## Setup

```bash
conda env create -f environment.yml      # creates the "eecs6111" environment
conda activate eecs6111
python -m pytest                         # 315 tests, incl. OPT vs brute force
```

After changing dependencies: `conda env update -f environment.yml --prune`.
Without conda: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.

## Layout

| module | purpose |
| --- | --- |
| `sched_sim/model.py` | `Job` (with optional declared `limit`), `JobView` (what the scheduler sees: release, speeds, limit; never the size), `Instance` (with `lam`), `Schedule`; `limit_instance` (declared-limit model), `random_instance` (speed model), the proposal's lower-bound instance |
| `sched_sim/policies.py` | declared-limit baselines `FCFS`, `SLF` (shortest declared limit first), `Delayed(tau)`, `DelayedSLF` (Hoogeveen-Vestjens delayed SPT on the limits), `StaggeredDelayedSLF` (a different waiting threshold per machine); speed-model rules `RandomIdle`, `OldestFastest`, `SpeedThreshold(alpha)` |
| `sched_sim/traces.py` | Parallel Workloads Archive (SWF) loader: single-node jobs, requested time as `u_j`, run time as `p_j`; drops jobs that fail at start-up |
| `sched_sim/simulator.py` | exact discrete-event simulator (supports `(1+eps)` speed augmentation) |
| `sched_sim/offline.py` | exact offline `Opt` (Pareto DP over subsets, n <= ~12) and a cheap lower bound for larger n |
| `sched_sim/executor.py` | runs a policy on **real worker processes** (one OS process per thread); speed is emulated by duty-cycling the CPU |
| `sched_sim/monitor.py` | background psutil sampler: per-process CPU/RSS, per-core CPU, memory |
| `sched_sim/experiments.py` | parallel sweep of trials over a process pool, timing every trial |
| `sched_sim/alpha_sweep.py` | worst-case test of `DelayedSLF(alpha)` on one machine, against adversarial inputs with exact OPT |
| `sched_sim/multi_sweep.py` | the same on `m` machines, for uniform and staggered thresholds |
| `sched_sim/worst_search.py` | local search with exact OPT for bad inputs for Rule 1 (evidence that its ratio is exactly `1 + sqrt(lam)`) |
| `sched_sim/machine_sweep.py` | how the ratio depends on `m`: the lower-bound instances of `docs/notes/multi_machine_ratio.md`, for `m` = 1 to 16 |
| `sched_sim/plots.py` | Gantt charts, runtime / waiting-time bars, CPU and memory timelines, ratio plots |

## Usage

All outputs go to `results/<timestamp>-<command>/` (change with `--out`).

```bash
# 1. Exact simulation of one declared-limit instance: every baseline vs OPT, stacked Gantt charts
python -m sched_sim simulate -n 9 -m 2 --lam 8 --size-dist extremes --u-min 1 --u-max 32
#    --size-dist: uniform | loguniform | low (p = u/lam) | high (p = u) | extremes

# the proposal's lower-bound example with uninformative limits (all u_j = L, lam = L / delta)
python -m sched_sim simulate --lower-bound -n 7 -m 1 --p-min 1 --p-max 64

# a real trace (Parallel Workloads Archive, SWF): first 200 single-node jobs, 4 workers, time in hours
python -m sched_sim simulate --trace path/to/log.swf -n 200 -m 4
#    --trace-min-runtime 60  : drop jobs shorter than 60 s (failed at start-up)
#    --trace-lam-filter      : drop jobs with u/p > --lam (default: lam = largest u/p kept)

# 2. Real multi-process execution with resource monitoring
python -m sched_sim execute -n 12 -m 3 --lam 4 --time-scale 0.05 --policies FCFS SLF DelayedSLF

# 3. Parallel experiment sweep over m x lam x size distribution (declared-limit model)
python -m sched_sim experiment -n 8 --trials 20 --workers 4
python -m sched_sim experiment --quick --trials 5
python -m sched_sim experiment --ms 1 4 8 --lams 4 24 --size-dists uniform   # choose the swept values

# Large instances: many online jobs. Above --max-opt-n the reference is a lower bound on OPT
# (the larger of sum(r_j + p_j) and preemptive SRPT on one machine of speed m), so the printed
# ratios are upper bounds on the true ALG/OPT. Read the flow-time columns: for long arrival
# streams sum C_j is dominated by the release times and its ratio is close to 1 for every rule.
python -m sched_sim experiment -n 2000 --trials 5 --ms 1 4 16 --lams 4 24 --load 0.95
python -m sched_sim simulate -n 500 -m 4 --lam 24 --load 0.95

# Worst-case test of the waiting threshold alpha of DelayedSLF (one machine): every policy is run
# against adversarial instances built against it, and compared with the exact optimum.
python -m sched_sim.alpha_sweep --lams 1 4 16 64 256
# The same on m machines, uniform vs staggered thresholds (a few minutes)
python -m sched_sim.multi_sweep --ms 1 2 3 4 --lams 1 4 16 64 256
# Ratio vs number of machines m, with the proved bounds (about a minute)
python -m sched_sim.machine_sweep --ms 1 2 3 4 6 8 12 16 --lam 64
python -m sched_sim.worst_search --ms 1 2 3 --lams 4 16 64 256   # Rule 1 worst case, exact OPT
python -m sched_sim experiment --grid speeds --quick     # the earlier speed-model grid
```

Policy strings: `FCFS`, `SLF`, `DelayedSLF` or `DelayedSLF:<alpha>` (eligible once `t >= alpha * u_j`),
`Delayed:<tau>` where `<tau>` is a number or one of `0`, `p_min`, `p_max`, `sqrt` (= sqrt(p_min p_max)),
`p_max/H`; `Staggered:<spec>` with one threshold per machine, e.g. `Staggered:half:1` (half of the
machines never wait, the other half wait until `t >= u_j`) or `Staggered:0,1`; speed model only: `RandomIdle`, `OldestFastest`, `SpeedThreshold:<alpha>`. Without
`--policies`, each command runs the baselines of the instance's model.

## Adding a policy

Subclass `Policy` in `sched_sim/policies.py`, implement
`decide(now, waiting, idle) -> [(job_id, thread), ...]` and, if the policy waits on a timer,
`next_wakeup(now, waiting)`. Register it in `make_policy`. The same object then works in the
simulator, the real executor, and the experiment runner.
