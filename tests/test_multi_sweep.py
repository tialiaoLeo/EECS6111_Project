"""Tests for StaggeredDelayedSLF and the multi-machine adversarial sweep (multi_sweep.py)."""

import math

import pytest

from sched_sim import (
    SLF,
    DelayedSLF,
    Instance,
    Job,
    StaggeredDelayedSLF,
    limit_instance,
    make_policy,
    offline_opt,
    simulate,
)
from sched_sim.multi_sweep import (
    FAMILIES,
    _lock_batch_opt_ub,
    _spt_two_sizes,
    burst_kt,
    exact_m_trap_opt,
    exact_two_size_trap_opt,
    few_short,
    m_batch,
    m_trap,
    overest_lock,
    ratio,
    spt_m,
    staggered_trap,
    trap_batch,
)
from sched_sim.policies import Context, resolve_staggered_alphas


# --------------------------------------------------------------------------- StaggeredDelayedSLF


def test_resolve_staggered_alphas_presets_and_validation():
    ctx4 = Context(m=4, p_min=1.0, p_max=16.0, H=1.0, lam=16.0)
    assert resolve_staggered_alphas("half:1", ctx4) == (0.0, 0.0, 1.0, 1.0)
    assert resolve_staggered_alphas("half:sqrt", ctx4) == pytest.approx((0.0, 0.0, 0.25, 0.25))
    assert resolve_staggered_alphas("linear:1", ctx4) == pytest.approx((0.0, 1 / 3, 2 / 3, 1.0))
    assert resolve_staggered_alphas("cautious1:1", ctx4) == (0.0, 0.0, 0.0, 1.0)
    assert resolve_staggered_alphas("greedy1:0.5", ctx4) == (0.0, 0.5, 0.5, 0.5)
    assert resolve_staggered_alphas("0,0.25,0.5,1", ctx4) == (0.0, 0.25, 0.5, 1.0)
    assert resolve_staggered_alphas([0.0, 0.5, 0.5, 1.0], ctx4) == (0.0, 0.5, 0.5, 1.0)

    ctx1 = Context(m=1, p_min=1.0, p_max=16.0, H=1.0, lam=16.0)
    assert resolve_staggered_alphas("half:sqrt", ctx1) == pytest.approx((0.25,))
    assert resolve_staggered_alphas("linear:1", ctx1) == (1.0,)

    with pytest.raises(ValueError, match="expected 4"):
        resolve_staggered_alphas("0,1", ctx4)
    with pytest.raises(ValueError, match="non-negative"):
        resolve_staggered_alphas([-0.1, 1.0, 1.0, 1.0], ctx4)


def test_staggered_strictest_worker_matches_smallest_limit_first():
    # At t = 5, both workers (alpha=0, alpha=1) are idle; waiting jobs have limits 2 and 10.
    # Worker 1 (alpha=1) should take u=2 and worker 0 (alpha=0) should take u=10 so both start at 5.
    jobs = [
        Job(0, 5.0, 2.0, (1.0, 1.0), 2.0),
        Job(1, 5.0, 10.0, (1.0, 1.0), 10.0),
    ]
    inst = Instance(jobs, 2, 2.0, 10.0, lam=1.0)
    s = simulate(inst, make_policy("Staggered:0,1"))
    s.validate()
    assert s.assignments[0].thread == 1 and s.assignments[0].start == pytest.approx(5.0)
    assert s.assignments[1].thread == 0 and s.assignments[1].start == pytest.approx(5.0)


@pytest.mark.parametrize("seed", range(10))
def test_uniform_staggered_matches_delayed_slf(seed):
    inst = limit_instance(12, 3, lam=8.0, size_dist="extremes", seed=seed)
    a = simulate(inst, DelayedSLF(0.25))
    b = simulate(inst, StaggeredDelayedSLF([0.25, 0.25, 0.25]))
    a.validate()
    b.validate()
    assert a.total_completion == pytest.approx(b.total_completion)


@pytest.mark.parametrize("spec", ["Staggered:half:1", "Staggered:half:sqrt", "Staggered:linear:1", "Staggered:cautious1:1"])
def test_staggered_cli_specs_feasible_and_no_better_than_opt(spec):
    inst = limit_instance(8, 3, lam=4.0, size_dist="extremes", seed=7)
    s = simulate(inst, make_policy(spec))
    s.validate()
    assert s.total_completion >= offline_opt(inst).total_completion - 1e-6


# --------------------------------------------------------------------------- multi_sweep exact OPT


@pytest.mark.parametrize("m", [1, 2, 3])
@pytest.mark.parametrize("sizes", [[1.0, 2.0, 4.0, 8.0, 16.0], [1.0, 1.0, 1.0, 5.0, 5.0, 5.0, 5.0]])
def test_spt_m_matches_exact_offline_opt(m, sizes):
    jobs = [Job(i, 0.0, p, (1.0,) * m, p) for i, p in enumerate(sizes)]
    inst = Instance(jobs, m, min(sizes), max(sizes), lam=1.0)
    assert spt_m(sizes, m) == pytest.approx(offline_opt(inst).total_completion)


@pytest.mark.parametrize("m", [1, 2, 3, 4])
@pytest.mark.parametrize("n_long", [0, 1, 2, 5])
@pytest.mark.parametrize("n_unit", [0, 1, 3, 10])
def test_spt_two_sizes_matches_spt_m(m, n_long, n_unit):
    big = 17.5
    assert _spt_two_sizes(m, n_long, big, n_unit) == pytest.approx(spt_m([big] * n_long + [1.0] * n_unit, m))


@pytest.mark.parametrize("m", [1, 2, 3])
@pytest.mark.parametrize("lam", [1.0, 4.0, 16.0])
@pytest.mark.parametrize("make", [SLF, lambda: DelayedSLF(0.5), lambda: StaggeredDelayedSLF("half:1")])
def test_m_trap_closed_form_opt_matches_exact_search(m, lam, make):
    policy = make()
    inst = m_trap(policy, m, lam, k=6)
    exact = offline_opt(inst, max_n=12).total_completion
    assert inst.meta["opt"] == pytest.approx(exact, rel=1e-9)


def test_exact_m_trap_opt_matches_offline_opt_general_t():
    # Also test moderate big/t where OPT splits unit jobs before and after big.
    for m in (2, 3):
        for t in (0.5, 2.5, 5.0, 8.0):
            big, k = 6.0, 5
            jobs = [Job(i, 0.0, big, (1.0,) * m, big) for i in range(m)]
            jobs += [Job(m + i, t, 1.0, (1.0,) * m, 1.0) for i in range(k)]
            inst = Instance(jobs, m, 1.0, big, lam=1.0)
            assert exact_m_trap_opt(m, big, t, k) == pytest.approx(offline_opt(inst, max_n=12).total_completion)


# --------------------------------------------------------------------------- adversarial families


@pytest.mark.parametrize("m", [2, 3])
@pytest.mark.parametrize("policy_fn", [SLF, lambda: DelayedSLF(0.25), lambda: StaggeredDelayedSLF("half:1")])
def test_m_batch_makes_first_mk_started_jobs_long(m, policy_fn):
    lam, k = 16.0, 2
    policy = policy_fn()
    inst = m_batch(policy, m, lam, k=k)
    s = simulate(inst, policy)
    s.validate()
    order = sorted(s.assignments, key=lambda j: (s.assignments[j].start, j))
    assert all(inst.jobs[j].size == lam for j in order[: m * k])
    assert sum(j.size == lam for j in inst.jobs) == m * k


def test_staggered_trap_opt_ub_is_feasible_and_tight():
    # Small instance: opt_ub >= exact OPT.
    for m in (2, 3):
        for pol in (SLF(), DelayedSLF(0.5), StaggeredDelayedSLF("half:1")):
            inst = staggered_trap(pol, m, 4.0, k=5)
            exact = offline_opt(inst, max_n=12).total_completion
            assert inst.meta["opt"] >= exact - 1e-6
    # Large instance: opt_ub is within 2% of SRPT lower bound.
    inst = staggered_trap(StaggeredDelayedSLF("half:1"), 4, 16.0, k=200)
    assert inst.meta["opt"] <= 1.02 * inst.meta["opt_lb"]


def test_staggered_half_beats_uniform_on_few_short_and_traps():
    m, lam = 4, 64.0
    unif = DelayedSLF(lam ** -0.5)
    stag = StaggeredDelayedSLF("half:1")
    assert ratio(few_short(unif, m, lam), unif) == pytest.approx(1.0 + math.sqrt(lam))
    assert ratio(few_short(stag, m, lam), stag) <= 2.0 + 1e-6
    assert ratio(staggered_trap(stag, m, lam, k=200), stag) <= 2.5
    assert ratio(m_trap(SLF(), m, lam, k=200), SLF()) > 50.0


def test_all_multi_families_valid():
    policy = StaggeredDelayedSLF("half:1")
    for name, build in FAMILIES.items():
        inst = build(policy, 2, 16.0)
        inst.check_limits()
        assert inst.m == 2 and inst.name == name
        assert ratio(inst, policy) >= 1.0 - 1e-6


def test_exact_two_size_trap_opt_matches_offline_opt_for_partial_locks():
    for m in (2, 3):
        for q in range(1, m + 1):
            for t in (0.001, 2.0, 5.0):
                big, k = 6.0, 5
                jobs = [Job(i, 0.0, big, (1.0,) * m, big) for i in range(q)]
                jobs += [Job(q + i, t, 1.0, (1.0,) * m, 1.0) for i in range(k)]
                inst = Instance(jobs, m, 1.0, big, lam=1.0)
                assert exact_two_size_trap_opt(m, q, big, t, k) == pytest.approx(
                    offline_opt(inst, max_n=12).total_completion
                )


def test_lock_batch_opt_ub_feasible_and_tight():
    # Small instance: opt_ub >= exact OPT.
    m, q, big, t = 2, 1, 20.0, 0.001
    batch = [4.0, 4.0, 1.0, 1.0, 1.0, 1.0]
    jobs = [Job(i, 0.0, big, (1.0,) * m, big) for i in range(q)]
    jobs += [Job(q + i, t, p, (1.0,) * m, 4.0) for i, p in enumerate(batch)]
    inst = Instance(jobs, m, 1.0, big, lam=4.0)
    ub = _lock_batch_opt_ub(m, q, big, t, batch)
    exact = offline_opt(inst, max_n=12).total_completion
    assert ub >= exact - 1e-6
    assert ub <= 1.05 * exact

    # Large trap_batch instance: opt_ub is within 1% of the valid OPT lower bound (max(spt_m, srpt)).
    tb = trap_batch(StaggeredDelayedSLF("half:1"), 4, 64.0)
    assert tb.meta["opt"] <= 1.01 * tb.meta["opt_lb"]


def test_stronger_adversaries_separate_balanced_and_unbalanced_splits():
    m, lam = 4, 64.0
    half = StaggeredDelayedSLF("half:1")
    caut1 = StaggeredDelayedSLF("cautious1:1")
    grdy1 = StaggeredDelayedSLF("greedy1:1")

    # burst_kt exposes O(m) capacity loss on caut1 while half stays <= 2.1.
    assert ratio(burst_kt(caut1, m, lam), caut1) > 3.5
    assert ratio(burst_kt(half, m, lam), half) <= 2.1

    # trap_batch exposes ~(m/c)*sqrt(lam): ~2*sqrt(lam) for half vs ~4*sqrt(lam) for caut1.
    r_half_tb = ratio(trap_batch(half, m, lam), half)
    r_caut1_tb = ratio(trap_batch(caut1, m, lam), caut1)
    assert 1.6 * math.sqrt(lam) <= r_half_tb <= 2.1 * math.sqrt(lam)
    assert r_caut1_tb > 3.0 * math.sqrt(lam)

    # overest_lock exposes carry-in sqrt(lam) term (~sqrt(lam) for half, larger for grdy1).
    r_half_ol = ratio(overest_lock(half, m, lam), half)
    r_grdy1_ol = ratio(overest_lock(grdy1, m, lam), grdy1)
    assert r_half_ol > 0.8 * math.sqrt(lam)
    assert r_grdy1_ol > r_half_ol


def test_stag_half_satisfies_proved_upper_bound():
    policy = StaggeredDelayedSLF("half:1")
    for m in (2, 3, 4):
        ub_factor = 6.0 if m % 2 == 0 else (6.0 + math.sqrt(6.0))
        for lam in (1.0, 4.0, 16.0, 64.0):
            bound = ub_factor * math.sqrt(lam) - (1.0 if m % 2 == 0 else 2.0)
            for name, build in FAMILIES.items():
                r = ratio(build(policy, m, lam), policy)
                assert r <= bound + 1e-6, f"{name} m={m} lam={lam}: {r} > {bound}"

