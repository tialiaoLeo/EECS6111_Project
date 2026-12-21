"""Tests for docs/notes/multi_machine_ratio.md and sched_sim/machine_sweep.py."""

import math

import numpy as np
import pytest

from sched_sim import SLF, DelayedSLF, StaggeredDelayedSLF, limit_instance, offline_opt, simulate
from sched_sim.machine_sweep import (
    batch,
    block,
    greedy_count,
    lock_batch,
    overest,
    proved_bounds,
    run,
    short_trap,
    slf_cost,
    spt_cost,
    two_level_ratio,
    wait_or_block,
)
from sched_sim.worst_search import rule1_ratio, search

# --------------------------------------------------------------------------- Lemma 2: SLF <= sqrt(lam) * SPT


@pytest.mark.parametrize("lam", [1.0, 2.0, 4.0, 16.0, 100.0])
@pytest.mark.parametrize("dist", ["uniform", "extremes"])
def test_limit_order_costs_at_most_sqrt_lam_times_best_order(lam, dist):
    rng = np.random.default_rng(int(lam * 10) + len(dist))
    for _ in range(300):
        n = int(rng.integers(1, 40))
        u = np.sort(rng.choice([1.0, 2.0, 3.0, 8.0, 30.0, 100.0], size=n))
        lo = u / lam
        p = rng.uniform(lo, u) if dist == "uniform" else np.where(rng.random(n) < 0.5, lo, u)
        assert slf_cost(list(p)) <= math.sqrt(lam) * spt_cost(list(p)) * (1 + 1e-12)


@pytest.mark.parametrize("lam", [1.0, 3.0, 16.0, 64.0])
def test_two_level_identity_and_tightness(lam):
    s = math.sqrt(lam)
    for a in range(0, 30):
        for b in range(0, 60):
            if a + b == 0:
                continue
            slf = lam * a * (a + 1) / 2 + lam * a * b + b * (b + 1) / 2
            spt = b * (b + 1) / 2 + a * b + lam * a * (a + 1) / 2
            gap = (s - 1) * (b * (b + 1) / 2 - s * a * b + lam * a * (a + 1) / 2)
            assert s * spt - slf == pytest.approx(gap, rel=1e-9, abs=1e-9)
            assert two_level_ratio(a, b, lam) <= s + 1e-12
    if lam > 1:
        a = 4000
        assert two_level_ratio(a, round(s * a), lam) == pytest.approx(s, rel=1e-3)


def test_two_level_matches_direct_costs():
    sizes = [16.0] * 3 + [1.0] * 7
    assert two_level_ratio(3, 7, 16.0) == pytest.approx(slf_cost(sizes) / spt_cost(sizes))


# --------------------------------------------------------------------------- Theorem 1 (Rule 1 upper bound)


@pytest.mark.parametrize("m", [1, 2, 3])
@pytest.mark.parametrize("lam", [1.0, 4.0, 16.0, 64.0])
def test_rule1_ratio_at_most_one_plus_two_sqrt_lam(m, lam):
    bound = 1 + 2 * math.sqrt(lam)
    for seed in range(8):
        inst = limit_instance(
            7,
            m,
            lam=lam,
            limits=(1.0, 4.0, 16.0, 64.0),
            size_dist=("extremes", "low", "uniform")[seed % 3],
            load=(0.6, 1.6)[seed % 2],
            seed=seed,
        )
        alg = simulate(inst, DelayedSLF(lam ** -0.5))
        alg.validate()
        assert alg.total_completion <= bound * offline_opt(inst).total_completion + 1e-6


# --------------------------------------------------------------------------- lower-bound families


@pytest.mark.parametrize("m", [1, 2, 4, 6])
def test_rule1_short_trap_and_block_reach_one_plus_sqrt_lam_for_every_m(m):
    lam = 16.0
    rule1 = DelayedSLF(lam ** -0.5)
    inst = short_trap(rule1, m, lam)
    assert simulate(inst, rule1).total_completion / inst.meta["opt"] == pytest.approx(1 + math.sqrt(lam))
    inst = block(rule1, m, lam)
    r = simulate(inst, rule1).total_completion / inst.meta["opt"]
    assert 0.9 * (1 + math.sqrt(lam)) <= r <= 1 + math.sqrt(lam) + 1e-9


@pytest.mark.parametrize("m", [1, 2, 3, 5])
@pytest.mark.parametrize("make", [lambda lam: DelayedSLF(lam ** -0.5), lambda lam: StaggeredDelayedSLF("half:1")])
def test_batch_forces_sqrt_lam_for_every_m(m, make):
    lam = 16.0
    policy = make(lam)
    inst = batch(policy, m, lam)
    r = simulate(inst, policy).total_completion / inst.meta["opt"]
    assert r >= 0.85 * math.sqrt(lam)


def test_greedy_count_matches_split():
    lam = 16.0
    assert greedy_count(DelayedSLF(0.25), 4, lam) == 0
    assert greedy_count(StaggeredDelayedSLF("half:1"), 5, lam) == 2
    assert greedy_count(StaggeredDelayedSLF("cautious1:1"), 5, lam) == 4
    assert greedy_count(StaggeredDelayedSLF("greedy1:1"), 5, lam) == 1
    assert lock_batch(DelayedSLF(0.25), 4, lam) is None
    assert overest(DelayedSLF(0.25), 4, lam) is None


@pytest.mark.parametrize("m", [2, 3, 4])
@pytest.mark.parametrize("spec", ["half:1", "cautious1:1"])
def test_lock_batch_approaches_m_over_c_sqrt_lam(m, spec):
    lam = 16.0
    policy = StaggeredDelayedSLF(spec)
    c = m - greedy_count(policy, m, lam)
    inst = lock_batch(policy, m, lam)
    s = simulate(inst, policy)
    s.validate()
    r = s.total_completion / inst.meta["opt"]
    assert 0.9 * (m / c) * math.sqrt(lam) <= r <= (m / c) * math.sqrt(lam) * 1.001


def test_overest_grows_with_m_for_one_greedy_machine():
    lam = 256.0
    rs = []
    for m in (3, 6, 12):
        policy = StaggeredDelayedSLF("greedy1:1")
        inst = overest(policy, m, lam)
        rs.append(simulate(inst, policy).total_completion / inst.meta["opt"])
    assert rs[0] < rs[1] < rs[2]
    assert rs[2] >= 0.8 * (1 + math.sqrt(12 * lam / 2))


def test_sweep_ratios_stay_below_proved_upper_bounds():
    rows = run([1, 2, 3], 16.0)
    assert {r["policy"] for r in rows} == {"Rule1", "Rule2(half)", "caut1", "grdy1"}
    for r in rows:
        assert r["worst"] <= r["proved_upper"] + 1e-6
        assert r["proved_lower"] <= r["proved_upper"]
    lo, hi = proved_bounds("Rule2(half)", 4, 16.0)
    assert (lo, hi) == pytest.approx((8.0, 17.0))


# --------------------------------------------------------------------------- Theorem 7 and the search


@pytest.mark.parametrize("lam", [4.0, 16.0, 64.0])
@pytest.mark.parametrize("alpha", [0.0, 0.01, 0.125, 0.25, 0.5, 1.0, 2.0])
def test_one_machine_adversary_forces_one_plus_sqrt_lam(lam, alpha):
    policy = SLF() if alpha == 0.0 else DelayedSLF(alpha)
    r, start = wait_or_block(policy, lam)
    assert start == pytest.approx(alpha * lam)
    assert r >= 0.98 * (1 + math.sqrt(lam))
    if alpha > 0:
        assert r >= 0.98 * max(1 + alpha * lam, min(1 + lam, 1 + 1 / alpha))


def test_rule1_meets_the_one_machine_lower_bound_exactly():
    for lam in (4.0, 16.0, 64.0):
        r, _ = wait_or_block(DelayedSLF(lam ** -0.5), lam)
        assert r == pytest.approx(1 + math.sqrt(lam), rel=1e-3)


def test_worst_search_stays_in_proved_band():
    lam = 16.0
    assert rule1_ratio([(0.0, lam, 1.0)], 2, lam) == pytest.approx(1 + math.sqrt(lam))
    for m in (1, 2):
        best, rows = search(m, lam, restarts=3, steps=40, max_n=5, seed=m)
        assert 1.0 <= best <= 1 + 2 * math.sqrt(lam) + 1e-9
        assert rule1_ratio(rows, m, lam) == pytest.approx(best)
