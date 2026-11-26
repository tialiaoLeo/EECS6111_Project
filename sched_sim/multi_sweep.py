"""Multi-machine worst-case experiment comparing uniform DelayedSLF and StaggeredDelayedSLF.

On one machine, DelayedSLF(alpha) trades off waiting on a single short job (ratio 1 + alpha * lam)
against blocking a burst of tiny jobs (ratio 1 + 1 / alpha), forcing alpha = 1 / sqrt(lam) and
ratio 1 + sqrt(lam).

On m >= 2 identical machines, StaggeredDelayedSLF assigns different waiting thresholds
0 <= alpha_0 <= ... <= alpha_{m-1} across workers (e.g. half greedy with alpha = 0 and half
cautious with alpha = 1). This script tests whether staggering breaks the wait-vs-block trade-off
against adaptive deterministic adversaries and random instances:

Families (m identical workers):
  few_short       1..2m identical short jobs (u = lam, p = 1) at t = 0. Tests unnecessary idling.
  m_batch         m*(k + round(k*sqrt(lam))) jobs at t = 0 with limit u = lam; the first m*k jobs
                  started globally are long (p = lam), the rest short (p = 1). Tests the sqrt(lam)
                  same-limit lower bound.
  m_trap          m identical long jobs at t = 0; k unit jobs arrive just after the m-th long job
                  starts (k << t).
  staggered_trap  m decreasing long jobs released wave-by-wave (each just after the previous starts)
                  to trap all m machines simultaneously, followed by k unit jobs (k << t).
  burst_kt        large k ~ t unit burst after locking greedy machines (exposes O(m) capacity loss
                  for unbalanced splits like caut1) or after a staggered trap.
  overest_lock    q greedy-lock jobs at t = 0 followed by k ~ sqrt(q*m*lam) overestimated short
                  jobs (u = lam, p = 1) at t = eps; tests the carry-in O(sqrt(lam)) term.
  trap_batch      adaptive machine lock (greedy-lock or full trap) followed by an adaptive
                  same-limit batch (first k started are long, rest short); exposes (m/c)*sqrt(lam).
  random          worst ratio over random limit_instance trials with exact offline OPT.

Run:  python -m sched_sim.multi_sweep [--ms 2 4] [--lams 1 4 16 64 256] [--out results]
"""

from __future__ import annotations

import argparse
import csv
import heapq
import math
import time
from pathlib import Path

from .model import Instance, Job, limit_instance
from .offline import offline_opt, srpt_lower_bound
from .policies import FCFS, SLF, DelayedSLF, Policy, StaggeredDelayedSLF
from .simulator import simulate

EPS_ARRIVAL = 1e-3


def _instance(
    rows: list[tuple[float, float, float]],
    m: int,
    lam: float,
    name: str,
    opt: float | None = None,
) -> Instance:
    """rows: (release, size, limit). `opt`: exact (or tight feasible) OPT when known."""
    speeds = (1.0,) * m
    jobs = [Job(k, r, p, speeds, u) for k, (r, p, u) in enumerate(rows)]
    us = [u for *_, u in rows]
    inst = Instance(
        jobs,
        m,
        min(us) / lam,
        max(us),
        name=name,
        lam=lam,
        meta={} if opt is None else {"opt": opt},
    )
    inst.check_limits()
    return inst


def _start_order(inst: Instance, policy: Policy) -> list[int]:
    s = simulate(inst, policy)
    return sorted(s.assignments, key=lambda j: (s.assignments[j].start, j))


def spt_m(sizes: list[float], m: int) -> float:
    """Exact OPT for P || sum C_j (all r_j = 0): match largest jobs to smallest multipliers."""
    desc = sorted(sizes, reverse=True)
    return sum((idx // m + 1) * p for idx, p in enumerate(desc))


def _spt_two_sizes(m: int, n_long: int, big: float, n_unit: int) -> float:
    """O(1) exact OPT for n_long jobs of size `big` and n_unit jobs of size 1 on m machines at t=0.

    Matches spt_m([big] * n_long + [1.0] * n_unit, m) when big >= 1.
    """
    if m == 0:
        return 0.0 if (n_long == 0 and n_unit == 0) else float("inf")
    total = 0.0
    # First n_long largest jobs (size big) occupy indices 0 .. n_long - 1.
    if n_long:
        q, r = divmod(n_long, m)
        # Full blocks 1..q each appear m times; remainder r appears with multiplier (q + 1).
        sum_mult_long = m * q * (q + 1) // 2 + r * (q + 1)
        total += big * sum_mult_long
    if n_unit:
        # Remaining n_unit jobs occupy indices n_long .. n_long + n_unit - 1.
        n_tot = n_long + n_unit
        q_tot, r_tot = divmod(n_tot, m)
        sum_tot = m * q_tot * (q_tot + 1) // 2 + r_tot * (q_tot + 1)
        q_l, r_l = divmod(n_long, m)
        sum_l = m * q_l * (q_l + 1) // 2 + r_l * (q_l + 1)
        total += 1.0 * (sum_tot - sum_l)
    return total


def exact_two_size_trap_opt(m: int, q_long: int, big: float, t: float, k: int) -> float:
    """Exact OPT for q_long <= m jobs of size `big` at r=0 and k unit jobs at r=t (t <= big).

    In OPT, some a in 0..q_long long jobs start at t=0 (finishing at `big`, freeing a machines at
    max(big, t)); the remaining rem_long = q_long - a long jobs and k unit jobs start at or after t
    on the (m - a) early machines (free at t) and the a late machines (free at max(big, t)).
    Because _spt_two_sizes is discretely convex in n_unit, binary search finds the exact split of
    the k unit jobs in O(log k) time.
    """
    a_early = t
    a_late = max(big, t)
    best = float("inf")
    for a in range(q_long + 1):
        rem_long = q_long - a
        early_m = m - a
        late_m = a
        base = a * big
        if early_m == 0:
            cost = base + (rem_long + k) * a_late + _spt_two_sizes(late_m, rem_long, big, k)
            if cost < best:
                best = cost
            continue
        if late_m == 0:
            cost = base + (rem_long + k) * a_early + _spt_two_sizes(early_m, rem_long, big, k)
            if cost < best:
                best = cost
            continue
        for l_early in range(rem_long + 1):
            l_late = rem_long - l_early

            def eval_split(k_early: int) -> float:
                k_late = k - k_early
                c_early = (l_early + k_early) * a_early + _spt_two_sizes(early_m, l_early, big, k_early)
                c_late = (l_late + k_late) * a_late + _spt_two_sizes(late_m, l_late, big, k_late)
                return base + c_early + c_late

            lo, hi = 0, k
            while lo < hi:
                mid = (lo + hi) // 2
                if eval_split(mid) <= eval_split(mid + 1):
                    hi = mid
                else:
                    lo = mid + 1
            cost = eval_split(lo)
            if cost < best:
                best = cost
    return best


def exact_m_trap_opt(m: int, big: float, t: float, k: int) -> float:
    """Exact OPT for m identical jobs of size `big` at r=0 and k unit jobs at r=t (t <= big)."""
    return exact_two_size_trap_opt(m, m, big, t, k)


def _lock_batch_opt_ub(m: int, q_long: int, big: float, t: float, batch_sizes: list[float]) -> float:
    """Tight feasible schedule upper bound on OPT for q_long lock jobs at r=0 and a batch at r=t.

    Tries all a in 0..q_long lock jobs started at t=0 (occupying a machines until max(big, t)),
    then runs all remaining jobs (q_long - a lock jobs + batch) in SPT order on the earliest
    available machine. Every candidate is feasible, so ALG / opt_ub <= ALG / OPT.
    """
    best = float("inf")
    a_late = max(big, t)
    for a in range(q_long + 1):
        rem_sizes = sorted(batch_sizes + [big] * (q_long - a))
        heap = [t] * (m - a) + [a_late] * a
        heapq.heapify(heap)
        cost = a * big
        for p in rem_sizes:
            avail = heapq.heappop(heap)
            finish = avail + p
            cost += finish
            heapq.heappush(heap, finish)
        if cost < best:
            best = cost
    return best


def _staggered_trap_opt_ub(m: int, trappers: list[tuple[float, float, float]], t: float, k: int) -> float:
    """Tight feasible schedule upper bound on OPT for staggered_trap.

    Tries all 2^m subsets S of trappers started immediately at their release times r_w on |S|
    dedicated machines; remaining machines process unit jobs starting at t (or after trappers if
    |S| == m), followed by any remaining trappers in SPT order.
    Because every candidate is a valid feasible schedule, ALG / opt_ub <= ALG / OPT.
    """
    best = float("inf")
    for mask in range(1 << m):
        early = [trappers[w] for w in range(m) if (mask >> w) & 1]
        late = [trappers[w] for w in range(m) if not ((mask >> w) & 1)]
        n_early = len(early)
        n_late = m - n_early

        if n_late == 0:
            # All m machines run their assigned trapper immediately, then greedily serve k unit jobs.
            heap = [max(r + p, t) for r, p, _ in early]
            heapq.heapify(heap)
            cost = sum(r + p for r, p, _ in early)
            for _ in range(k):
                avail = heapq.heappop(heap)
                finish = avail + 1.0
                cost += finish
                heapq.heappush(heap, finish)
            if cost < best:
                best = cost
            continue

        # n_early machines run `early` immediately; n_late machines start unit jobs at t, then `late`.
        cost = sum(r + p for r, p, _ in early)
        # Put all k unit jobs on the n_late machines starting at t, then the n_late trappers (SPT).
        sizes = [1.0] * k + [p for _, p, _ in late]
        cost += (k + n_late) * t + spt_m(sizes, n_late)
        if cost < best:
            best = cost
    return best


def few_short(policy: Policy, m: int, lam: float) -> Instance:
    """Worst over c in 1..2m identical short jobs (u = lam, p = 1) arriving at t = 0."""
    best_inst: Instance | None = None
    best_ratio = -1.0
    for c in range(1, 2 * m + 1):
        opt = spt_m([1.0] * c, m)
        inst = _instance([(0.0, 1.0, lam)] * c, m, lam, "few_short", opt=opt)
        r = simulate(inst, policy).total_completion / opt
        if r > best_ratio:
            best_ratio = r
            best_inst = inst
    assert best_inst is not None
    return best_inst


def m_batch(policy: Policy, m: int, lam: float, k: int = 6) -> Instance:
    """m*k long and m*round(k*sqrt(lam)) short jobs at t=0 with limit u=lam.

    Probing with all sizes = lam ensures that up until the (m*k)-th job starts, every observed
    completion matches the real instance, so the first m*k jobs started by any deterministic
    non-clairvoyant policy are guaranteed to be the long jobs.
    """
    s = max(1, round(k * math.sqrt(lam)))
    n = m * (k + s)
    probe = _instance([(0.0, lam, lam)] * n, m, lam, "m_batch_probe")
    order = _start_order(probe, policy)
    long_ids = set(order[: m * k])
    sizes = [lam if i in long_ids else 1.0 for i in range(n)]
    return _instance([(0.0, p, lam) for p in sizes], m, lam, "m_batch", opt=spt_m(sizes, m))


def m_trap(policy: Policy, m: int, lam: float, k: int = 400) -> Instance:
    """m identical long jobs at t = 0; k unit jobs arrive just after the m-th long job starts."""
    big = 1000.0 * k * lam
    probe = _instance([(0.0, big, big)] * m, m, lam, "m_trap_probe")
    sched = simulate(probe, policy)
    t = max(a.start for a in sched.assignments.values()) + EPS_ARRIVAL
    opt = exact_m_trap_opt(m, big, t, k)
    rows = [(0.0, big, big)] * m + [(t, 1.0, 1.0)] * k
    return _instance(rows, m, lam, "m_trap", opt=opt)


def staggered_trap(policy: Policy, m: int, lam: float, k: int = 400) -> Instance:
    """Wave-by-wave adaptive trap: m decreasing long jobs released sequentially right after each
    previous trapper starts, attempting to lock all m machines simultaneously before k unit jobs.
    """
    base = 1000.0 * k * lam
    sizes = [(2 * (m - 1 - w) + 1) * base for w in range(m)]
    trappers: list[tuple[float, float, float]] = [(0.0, sizes[0], sizes[0])]
    for w in range(1, m):
        probe = _instance(trappers, m, lam, "staggered_probe")
        sched = simulate(probe, policy)
        s_prev = sched.assignments[w - 1].start
        trappers.append((s_prev + EPS_ARRIVAL, sizes[w], sizes[w]))
    probe = _instance(trappers, m, lam, "staggered_probe")
    sched = simulate(probe, policy)
    t = max(a.start for a in sched.assignments.values()) + EPS_ARRIVAL
    opt_ub = _staggered_trap_opt_ub(m, trappers, t, k)
    rows = trappers + [(t, 1.0, 1.0)] * k
    inst = _instance(rows, m, lam, "staggered_trap", opt=opt_ub)
    lb = srpt_lower_bound(inst)
    if lb is not None:
        inst.meta["opt_lb"] = lb
    return inst


def burst_kt(policy: Policy, m: int, lam: float, big: float = 250.0) -> Instance:
    """Large k ~ t unit burst after locking machines.

    Tests two mechanisms and returns the harder one for `policy`:
    1. Greedy-lock burst: q in 1..m lock jobs (u = p = big) at t = 0; as soon as any lock job
       starts at t = 0 (or after all q start for uniform-delayed policies), release k = (m - q)*big
       (or m*big) unit jobs. Exposes O(m) capacity loss on unbalanced splits like Stag(caut1:1).
    2. Staggered-trap k ~ t burst: m decreasing trappers (scale `big`) followed by k ~ 2*t unit
       jobs right after the last trapper starts.
    """
    best_inst: Instance | None = None
    best_ratio = -1.0

    # Candidate 1: q identical lock jobs at t = 0 + large unit burst.
    for q in range(1, m + 1):
        probe = _instance([(0.0, big, big)] * q, m, lam, "burst_kt_probe")
        sched = simulate(probe, policy)
        starts = [a.start for a in sched.assignments.values()]
        n_greedy_started = sum(1 for s in starts if s <= 1e-6)
        t = EPS_ARRIVAL if n_greedy_started > 0 else max(starts) + EPS_ARRIVAL
        if t > big:
            continue
        free_m = max(1, m - n_greedy_started) if n_greedy_started > 0 else m
        k = min(1200, max(100, int(round(free_m * big))))
        opt = exact_two_size_trap_opt(m, q, big, t, k)
        rows = [(0.0, big, big)] * q + [(t, 1.0, 1.0)] * k
        inst = _instance(rows, m, lam, "burst_kt", opt=opt)
        r = simulate(inst, policy).total_completion / opt
        if r > best_ratio:
            best_ratio = r
            best_inst = inst

    # Candidate 2: staggered trap with k ~ t unit jobs.
    base = 100.0
    sizes = [(2 * (m - 1 - w) + 1) * base for w in range(m)]
    trappers: list[tuple[float, float, float]] = [(0.0, sizes[0], sizes[0])]
    for w in range(1, m):
        probe = _instance(trappers, m, lam, "burst_kt_stag_probe")
        sched = simulate(probe, policy)
        s_prev = sched.assignments[w - 1].start
        trappers.append((s_prev + EPS_ARRIVAL, sizes[w], sizes[w]))
    probe = _instance(trappers, m, lam, "burst_kt_stag_probe")
    sched = simulate(probe, policy)
    t = max(a.start for a in sched.assignments.values()) + EPS_ARRIVAL
    k = min(1200, max(200, int(round(2.0 * t))))
    opt_ub = _staggered_trap_opt_ub(m, trappers, t, k)
    inst = _instance(trappers + [(t, 1.0, 1.0)] * k, m, lam, "burst_kt", opt=opt_ub)
    lb = srpt_lower_bound(inst)
    if lb is not None:
        inst.meta["opt_lb"] = lb
    r = simulate(inst, policy).total_completion / opt_ub
    if r > best_ratio:
        best_ratio = r
        best_inst = inst

    assert best_inst is not None
    return best_inst


def overest_lock(policy: Policy, m: int, lam: float) -> Instance:
    """Greedy-lock + overestimated short burst (u = lam, p = 1) testing the carry-in sqrt(lam) term.

    Releases q in 1..m lock jobs of size L at t = 0 (with L in {lam, 0.5*lam, sqrt(lam)} >= 1) and
    k ~ sqrt(2*q*m*lam) short jobs (u = lam, p = 1) at t = eps. On Stag(half:1), the greedy
    machines lock on [0, L) while cautious machines idle until alpha * lam, hitting ~1 + sqrt(lam).
    On Stag(grdy1:1), locking the lone greedy machine hits ~1 + sqrt(m*lam/2).
    """
    best_inst: Instance | None = None
    best_ratio = -1.0
    cand_L = sorted({max(1.0, float(L)) for L in (lam, 0.5 * lam, math.sqrt(lam))})
    for q in range(1, m + 1):
        for L in cand_L:
            k_base = max(1, int(round(math.sqrt(2.0 * q * m * L))))
            for k in sorted({k_base, max(1, int(round(math.sqrt(2.0 * q * m * lam))))}):
                opt = exact_two_size_trap_opt(m, q, L, EPS_ARRIVAL, k)
                rows = [(0.0, L, L)] * q + [(EPS_ARRIVAL, 1.0, lam)] * k
                inst = _instance(rows, m, lam, "overest_lock", opt=opt)
                r = simulate(inst, policy).total_completion / opt
                if r > best_ratio:
                    best_ratio = r
                    best_inst = inst
    assert best_inst is not None
    return best_inst


def trap_batch(policy: Policy, m: int, lam: float, batch_scale: int = 8) -> Instance:
    """Combined trap + adaptive same-limit batch adversary.

    Tests two mechanisms and returns the harder one for `policy`:
    1. Greedy-lock + batch: probes how many machines g0 start immediately at t = 0; if 1 <= g0 < m,
       locks those g0 greedy machines for the entire duration of an adaptive same-limit batch
       (u = lam) served only by the remaining c0 = m - g0 machines. Choosing k_long ~ batch_scale *
       (m * g0 / c0) ensures the quadratic batch OPT (k_long^2 * lam / m) dominates the linear lock
       cost (g0 * L ~ g0 * k_long * lam / c0), exposing ~(m / c0) * sqrt(lam) (~2*sqrt(lam) for
       Stag(half:1) and ~m*sqrt(lam) for Stag(caut1:1)).
    2. Full m-machine trap + batch: locks all m machines with m long jobs at t = 0 and releases an
       adaptive same-limit batch right after the m-th lock job starts.
    """
    best_inst: Instance | None = None
    best_ratio = -1.0

    # Candidate 1: greedy-lock + adaptive batch (when 1 <= g0 < m machines start at t = 0).
    probe_big = 1000.0 * max(1.0, lam)
    probe0 = _instance([(0.0, probe_big, probe_big)] * m, m, lam, "trap_batch_g0")
    s0 = simulate(probe0, policy)
    g0 = sum(1 for a in s0.assignments.values() if a.start <= 1e-6)
    if 1 <= g0 < m:
        c0 = m - g0
        k_long = max(12, batch_scale * math.ceil(m * g0 / c0))
        s_short = max(1, int(round(k_long * math.sqrt(lam))))
        n_batch = k_long + s_short
        L = lam + (k_long * lam + s_short) / c0 + 10.0
        head = [(0.0, L, L)] * g0
        probe = _instance(head + [(EPS_ARRIVAL, lam, lam)] * n_batch, m, lam, "trap_batch_probe")
        order = [j for j in _start_order(probe, policy) if j >= g0]
        long_ids = set(order[:k_long])
        batch_sizes = [lam if (g0 + i) in long_ids else 1.0 for i in range(n_batch)]
        opt_ub = _lock_batch_opt_ub(m, g0, L, EPS_ARRIVAL, batch_sizes)
        rows = head + [(EPS_ARRIVAL, p, lam) for p in batch_sizes]
        inst = _instance(rows, m, lam, "trap_batch", opt=opt_ub)
        # Relaxing all release times to 0 gives a valid non-preemptive OPT lower bound spt_m.
        all_sizes = [L] * g0 + batch_sizes
        lb = spt_m(all_sizes, m)
        srpt_lb = srpt_lower_bound(inst)
        inst.meta["opt_lb"] = lb if srpt_lb is None else max(lb, srpt_lb)
        r = simulate(inst, policy).total_completion / opt_ub
        if r > best_ratio:
            best_ratio = r
            best_inst = inst

    # Candidate 2: full m-machine trap + adaptive batch.
    k_long = max(2, 4 * m)
    s_short = max(1, int(round(k_long * math.sqrt(lam))))
    n_batch = k_long + s_short
    L_full = 20.0 * (k_long * lam + s_short)
    head_full = [(0.0, L_full, L_full)] * m
    s_head = simulate(_instance(head_full, m, lam, "trap_batch_full_head"), policy)
    t_full = max(a.start for a in s_head.assignments.values()) + EPS_ARRIVAL
    probe_full = _instance(head_full + [(t_full, lam, lam)] * n_batch, m, lam, "trap_batch_full_probe")
    order_full = [j for j in _start_order(probe_full, policy) if j >= m]
    long_ids_full = set(order_full[:k_long])
    batch_sizes_full = [lam if (m + i) in long_ids_full else 1.0 for i in range(n_batch)]
    opt_ub_full = _lock_batch_opt_ub(m, m, L_full, t_full, batch_sizes_full)
    rows_full = head_full + [(t_full, p, lam) for p in batch_sizes_full]
    inst_full = _instance(rows_full, m, lam, "trap_batch", opt=opt_ub_full)
    all_sizes_full = [L_full] * m + batch_sizes_full
    lb_full = spt_m(all_sizes_full, m)
    srpt_lb_full = srpt_lower_bound(inst_full)
    inst_full.meta["opt_lb"] = lb_full if srpt_lb_full is None else max(lb_full, srpt_lb_full)
    r_full = simulate(inst_full, policy).total_completion / opt_ub_full
    if r_full > best_ratio:
        best_ratio = r_full
        best_inst = inst_full

    assert best_inst is not None
    return best_inst


FAMILIES = {
    "few_short": few_short,
    "m_batch": m_batch,
    "m_trap": m_trap,
    "staggered_trap": staggered_trap,
    "burst_kt": burst_kt,
    "overest_lock": overest_lock,
    "trap_batch": trap_batch,
}


def ratio(inst: Instance, policy: Policy) -> float:
    alg = simulate(inst, policy)
    alg.validate()
    opt = inst.meta["opt"] if "opt" in inst.meta else offline_opt(inst, max_n=12).total_completion
    return alg.total_completion / opt


def build_random_bank(m: int, lam: float, trials: int = 60, n: int = 8) -> list[tuple[Instance, float]]:
    """Pre-generate random instances and compute exact OPT once per (m, lam)."""
    bank: list[tuple[Instance, float]] = []
    for seed in range(trials):
        inst = limit_instance(
            n,
            m,
            lam=lam,
            limits=(1.0, 4.0, 16.0, 64.0),
            size_dist=("extremes", "low", "uniform")[seed % 3],
            load=(0.6, 1.0, 1.6)[(seed // 3) % 3],
            seed=seed,
        )
        opt = offline_opt(inst, max_n=max(12, n)).total_completion
        bank.append((inst, opt))
    return bank


def random_worst(policy: Policy, bank: list[tuple[Instance, float]]) -> float:
    worst = 1.0
    for inst, opt in bank:
        s = simulate(inst, policy)
        s.validate()
        worst = max(worst, s.total_completion / opt)
    return worst


def policies_for(lam: float) -> list[tuple[str, Policy]]:
    """Never-idle baselines, uniform DelayedSLF, and staggered per-machine DelayedSLF variants."""
    inv_sqrt = lam ** -0.5
    return [
        ("FCFS", FCFS()),
        ("SLF", SLF()),
        ("Uniform(1)", DelayedSLF(1.0)),
        ("Uniform(1/sqrt)", DelayedSLF(inv_sqrt)),
        ("Uniform(1/lam)", DelayedSLF(1.0 / lam)),
        ("Stag(half:1)", StaggeredDelayedSLF("half:1")),
        ("Stag(half:0.5)", StaggeredDelayedSLF("half:0.5")),
        ("Stag(half:sqrt)", StaggeredDelayedSLF("half:sqrt")),
        ("Stag(lin:1)", StaggeredDelayedSLF("linear:1")),
        ("Stag(lin:sqrt)", StaggeredDelayedSLF("linear:sqrt")),
        ("Stag(caut1:1)", StaggeredDelayedSLF("cautious1:1")),
        ("Stag(grdy1:1)", StaggeredDelayedSLF("greedy1:1")),
    ]


def run(ms: list[int], lams: list[float], random_trials: int = 60, random_n: int = 8) -> list[dict]:
    rows: list[dict] = []
    for m in ms:
        for lam in lams:
            bank = build_random_bank(m, lam, trials=random_trials, n=random_n) if random_trials > 0 else []
            for label, policy in policies_for(lam):
                res = {name: ratio(build(policy, m, lam), policy) for name, build in FAMILIES.items()}
                res["random"] = random_worst(policy, bank) if bank else 1.0
                worst = max(res, key=res.get)
                rows.append(
                    {
                        "m": m,
                        "lam": lam,
                        "policy": label,
                        **{k: round(v, 4) for k, v in res.items()},
                        "worst": round(res[worst], 4),
                        "worst_family": worst,
                        "sqrt_lam": round(math.sqrt(lam), 4),
                    }
                )
    return rows


def plot(rows: list[dict], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ms = sorted({r["m"] for r in rows})
    lams = sorted({r["lam"] for r in rows})
    fig, axes = plt.subplots(1, len(ms), figsize=(5.8 * len(ms), 4.4), squeeze=False)
    styles = [
        ("SLF", "^--", "tab:gray"),
        ("Uniform(1)", "x:", "tab:brown"),
        ("Uniform(1/sqrt)", "o-", "tab:blue"),
        ("Stag(half:1)", "s-", "tab:red"),
        ("Stag(half:0.5)", "D-", "tab:orange"),
        ("Stag(half:sqrt)", "v-", "tab:purple"),
        ("Stag(lin:1)", "P--", "tab:green"),
        ("Stag(caut1:1)", "*:", "tab:pink"),
    ]
    for ax, m in zip(axes[0], ms):
        for label, style, color in styles:
            ys = [next(r["worst"] for r in rows if r["m"] == m and r["lam"] == lam and r["policy"] == label) for lam in lams]
            ax.plot(lams, ys, style, color=color, linewidth=1.6, markersize=5, label=label)
        ax.plot(lams, [math.sqrt(v) for v in lams], "k:", linewidth=1.2, label="sqrt(lam)")
        ax.plot(lams, [2.0 * math.sqrt(v) for v in lams], "k-.", linewidth=1.2, label="2*sqrt(lam)")
        ax.plot(lams, [6.0 * math.sqrt(v) for v in lams], "k--", linewidth=1.1, alpha=0.6, label="6*sqrt(lam) (UB)")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xlabel("lam")
        ax.set_ylabel("worst ratio found (log scale)")
        ax.set_title(f"m = {m} identical machines")
        ax.grid(True, which="major", alpha=0.3)
        ax.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ms", type=int, nargs="+", default=[2, 4])
    ap.add_argument("--lams", type=float, nargs="+", default=[1, 4, 16, 64, 256])
    ap.add_argument("--random-trials", type=int, default=60)
    ap.add_argument("--random-n", type=int, default=8)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()

    t0 = time.time()
    rows = run(a.ms, a.lams, random_trials=a.random_trials, random_n=a.random_n)
    out = Path(a.out) / (time.strftime("%Y%m%d-%H%M%S") + "-multi-sweep")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "multi_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    plot(rows, out / "multi_sweep.png")

    names = list(FAMILIES) + ["random"]
    hdr = f"{'m':>2} {'lam':>5} {'policy':<16} " + " ".join(f"{n:>14}" for n in names) + f" {'WORST':>9}  family"
    print(hdr)
    last_group = None
    for r in rows:
        grp = (r["m"], r["lam"])
        if last_group is not None and grp != last_group:
            print("-" * len(hdr))
        last_group = grp
        print(
            f"{r['m']:>2d} {r['lam']:>5g} {r['policy']:<16} "
            + " ".join(f"{r[n]:>14.2f}" for n in names)
            + f" {r['worst']:>9.2f}  {r['worst_family']}"
        )
    print(f"\ndone in {time.time() - t0:.1f}s; wrote {out}")


if __name__ == "__main__":
    main()
