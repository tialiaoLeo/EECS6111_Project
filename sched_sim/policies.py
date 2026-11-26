"""Online non-clairvoyant, non-preemptive scheduling policies.

A policy only ever sees `JobView`s (release time, speeds and, in the declared-limit model,
the declared limit u_j; never the size).
The same policy objects drive both the discrete-event simulator and the real
multi-process executor.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .model import JobView

EPS = 1e-9


@dataclass
class Context:
    """Parameters the scheduler is allowed to know in advance."""

    m: int
    p_min: float
    p_max: float
    H: float
    lam: float = 1.0  # accuracy of declared limits: u_j / lam <= p_j <= u_j

    @property
    def delta(self) -> float:
        return self.p_max / self.p_min


class Policy:
    name = "policy"

    def reset(self, ctx: Context, seed: int | None = None) -> None:
        self.ctx = ctx
        self.rng = np.random.default_rng(seed)

    def decide(self, now: float, waiting: list[JobView], idle: list[int]) -> list[tuple[int, int]]:
        """Return (job_id, thread) pairs to start now.

        `waiting` is sorted by (release, id); `idle` lists idle thread ids.
        """
        raise NotImplementedError

    def next_wakeup(self, now: float, waiting: list[JobView]) -> float | None:
        """Earliest future time the policy wants to be called even without an event."""
        return None

    def __repr__(self) -> str:
        return self.name


def _fastest(job: JobView, threads: list[int]) -> int:
    return max(threads, key=lambda i: (job.speeds[i], -i))


def _limit(job: JobView) -> float:
    if job.limit is None:
        raise ValueError(f"job {job.id} has no declared limit; this policy needs the declared-limit model")
    return job.limit


class FCFS(Policy):
    """Oldest waiting job goes to the lowest-numbered idle thread (speed-oblivious)."""

    name = "FCFS"

    def decide(self, now, waiting, idle):
        return [(job.id, thread) for job, thread in zip(waiting, sorted(idle))]


class RandomIdle(Policy):
    """Oldest waiting job goes to a uniformly random idle thread."""

    name = "RandomIdle"

    def decide(self, now, waiting, idle):
        threads = list(idle)
        self.rng.shuffle(threads)
        return [(job.id, thread) for job, thread in zip(waiting, threads)]


class OldestFastest(Policy):
    """Oldest waiting job goes to the idle thread that is fastest for it."""

    name = "OldestFastest"

    def decide(self, now, waiting, idle):
        free = list(idle)
        out = []
        for job in waiting:
            if not free:
                break
            thread = _fastest(job, free)
            free.remove(thread)
            out.append((job.id, thread))
        return out


class Delayed(Policy):
    """Delayed rule: job j is eligible only once now >= r_j + tau.

    The eligible job that has waited longest runs on the fastest idle thread.
    `tau` may be a number or a callable of the Context.
    """

    def __init__(self, tau: float | str = "p_min", label: str | None = None):
        self.tau_spec = tau
        self.label = label

    @property
    def name(self) -> str:
        return self.label or f"Delayed(tau={self.tau_spec})"

    def reset(self, ctx, seed=None):
        super().reset(ctx, seed)
        self.tau = resolve_tau(self.tau_spec, ctx)

    def decide(self, now, waiting, idle):
        eligible = [j for j in waiting if j.release + self.tau <= now + EPS]
        return OldestFastest.decide(self, now, eligible, idle)

    def next_wakeup(self, now, waiting):
        future = [j.release + self.tau for j in waiting if j.release + self.tau > now + EPS]
        return min(future) if future else None


class SpeedThreshold(Policy):
    """Oldest-first, but job j only starts on thread i if s_ij >= max_k s_kj / alpha.

    Waits for a fast-enough thread instead of committing to a slow one.
    """

    def __init__(self, alpha: float = 2.0):
        self.alpha = alpha

    @property
    def name(self) -> str:
        return f"SpeedThreshold(alpha={self.alpha})"

    def decide(self, now, waiting, idle):
        free = list(idle)
        out = []
        for job in waiting:
            if not free:
                break
            best = max(job.speeds)
            ok = [i for i in free if job.speeds[i] * self.alpha >= best - EPS]
            if ok:
                thread = _fastest(job, ok)
                free.remove(thread)
                out.append((job.id, thread))
        return out


class SLF(Policy):
    """Shortest declared Limit First: SPT on the declared limits u_j instead of the hidden sizes.

    Never idles while a job waits. Ties go to the earlier release, then the lower id.
    """

    name = "SLF"

    def decide(self, now, waiting, idle):
        order = sorted(waiting, key=lambda v: (_limit(v), v.release, v.id))
        return OldestFastest.decide(self, now, order, idle)


class DelayedSLF(Policy):
    """Delayed SPT (Hoogeveen & Vestjens, IPCO 1996) with the declared limit u_j in place of p_j.

    Job j is eligible only once now >= alpha * u_j; among eligible jobs the smallest limit starts
    first. alpha = 1 is the classical rule. With exact limits (lam = 1) and one machine it is the
    2-competitive delayed SPT rule.
    """

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha

    @property
    def name(self) -> str:
        return "DelayedSLF" if self.alpha == 1.0 else f"DelayedSLF(alpha={self.alpha:g})"

    def decide(self, now, waiting, idle):
        eligible = [v for v in waiting if self.alpha * _limit(v) <= now + EPS]
        return SLF.decide(self, now, eligible, idle)

    def next_wakeup(self, now, waiting):
        future = [self.alpha * _limit(v) for v in waiting if self.alpha * _limit(v) > now + EPS]
        return min(future) if future else None


def _parse_alpha_token(token: str, ctx: Context) -> float:
    tok = token.strip().lower()
    if tok in ("sqrt", "invsqrt"):
        return ctx.lam ** -0.5
    if tok == "invlam":
        return 1.0 / ctx.lam
    return float(tok)


def resolve_staggered_alphas(spec: str | list[float] | tuple[float, ...], ctx: Context) -> tuple[float, ...]:
    """Resolve per-worker waiting thresholds (alpha_0, ..., alpha_{m-1}) for StaggeredDelayedSLF.

    Supported specs:
    - sequence of m floats (or 1 float broadcast to m);
    - comma-separated floats/tokens, e.g. '0,1' or '0,sqrt';
    - 'half[:hi]': floor(m/2) greedy workers (0) and ceil(m/2) cautious workers (hi, default 1);
    - 'linear[:hi]': m linearly spaced thresholds from 0 to hi (default 1);
    - 'cautious1[:hi]': m-1 greedy workers (0) and 1 cautious worker (hi, default 1);
    - 'greedy1[:hi]': 1 greedy worker (0) and m-1 cautious workers (hi, default 1).
    """
    m = ctx.m
    if not isinstance(spec, str):
        vals = tuple(float(x) for x in spec)
        if len(vals) == 1:
            vals = vals * m
        if len(vals) != m:
            raise ValueError(f"expected {m} thresholds for m={m} workers, got {len(vals)}")
        if any(v < 0 for v in vals):
            raise ValueError("thresholds must be non-negative")
        return vals

    s = spec.strip()
    if "," in s:
        vals = tuple(_parse_alpha_token(tok, ctx) for tok in s.split(","))
        if len(vals) != m:
            raise ValueError(f"expected {m} thresholds for m={m} workers, got {len(vals)} from {spec!r}")
        if any(v < 0 for v in vals):
            raise ValueError("thresholds must be non-negative")
        return vals

    mode, _, hi_tok = s.partition(":")
    key = mode.strip().lower()
    hi = _parse_alpha_token(hi_tok, ctx) if hi_tok else 1.0
    if hi < 0:
        raise ValueError("threshold must be non-negative")

    if key == "half":
        n_greedy = m // 2
        return (0.0,) * n_greedy + (hi,) * (m - n_greedy)
    if key == "linear":
        if m == 1:
            return (hi,)
        return tuple(hi * i / (m - 1) for i in range(m))
    if key == "cautious1":
        if m == 1:
            return (hi,)
        return (0.0,) * (m - 1) + (hi,)
    if key == "greedy1":
        if m == 1:
            return (hi,)
        return (0.0,) + (hi,) * (m - 1)
    # Fall back to a single threshold token broadcast to all workers.
    val = _parse_alpha_token(s, ctx)
    if val < 0:
        raise ValueError("threshold must be non-negative")
    return (val,) * m


class StaggeredDelayedSLF(Policy):
    """Per-worker threshold DelayedSLF for identical parallel machines.

    Worker i may start job j only once now >= alpha_i * u_j. Idle workers are matched from strictest
    (largest alpha_i) to most permissive (smallest alpha_i), each taking the eligible waiting job
    with the smallest declared limit u_j. This preserves SLF priority while maximizing starts.
    """

    def __init__(self, alphas: str | list[float] | tuple[float, ...] = "half:1", label: str | None = None):
        self.alphas_spec = alphas
        self.label = label
        self.alphas: tuple[float, ...] = ()
        self._pos_alphas: tuple[float, ...] = ()

    @property
    def name(self) -> str:
        if self.label:
            return self.label
        if isinstance(self.alphas_spec, str):
            return f"Staggered({self.alphas_spec})"
        fmt = ",".join(f"{a:g}" for a in self.alphas_spec)
        return f"Staggered({fmt})"

    def reset(self, ctx: Context, seed: int | None = None) -> None:
        super().reset(ctx, seed)
        self.alphas = resolve_staggered_alphas(self.alphas_spec, ctx)
        self._pos_alphas = tuple(sorted({a for a in self.alphas if a > 0.0}))

    def decide(self, now, waiting, idle):
        if not waiting or not idle:
            return []
        remaining = sorted(waiting, key=lambda v: (_limit(v), v.release, v.id))
        # Strictest idle workers choose first so permissive workers do not take easy jobs that a
        # strict worker could handle.
        workers = sorted(idle, key=lambda i: (-self.alphas[i], i))
        out: list[tuple[int, int]] = []
        for worker in workers:
            if not remaining:
                break
            alpha = self.alphas[worker]
            # Since `remaining` is sorted by limit u_j, if the smallest limit is ineligible,
            # no job in `remaining` is eligible on this worker.
            if alpha * _limit(remaining[0]) <= now + EPS:
                job = remaining.pop(0)
                out.append((job.id, worker))
        return out

    def next_wakeup(self, now, waiting):
        if not waiting or not self._pos_alphas:
            return None
        future = [a * _limit(v) for v in waiting for a in self._pos_alphas if a * _limit(v) > now + EPS]
        return min(future) if future else None


TAU_RULES = {
    "0": lambda c: 0.0,
    "p_min": lambda c: c.p_min,
    "p_max": lambda c: c.p_max,
    "sqrt": lambda c: math.sqrt(c.p_min * c.p_max),
    "p_max/H": lambda c: c.p_max / c.H,
}


def resolve_tau(spec: float | str, ctx: Context) -> float:
    if callable(spec):
        return float(spec(ctx))
    if isinstance(spec, str):
        if spec in TAU_RULES:
            return float(TAU_RULES[spec](ctx))
        return float(spec)
    return float(spec)


def make_policy(spec: str) -> Policy:
    """Build a policy from a CLI string, e.g. 'FCFS', 'SLF', 'DelayedSLF', 'DelayedSLF:0.5',
    'Delayed:sqrt', 'Delayed:2.5', 'SpeedThreshold:2'."""
    name, _, arg = spec.partition(":")
    key = name.lower()
    if key == "fcfs":
        return FCFS()
    if key in ("random", "randomidle"):
        return RandomIdle()
    if key in ("oldestfastest", "fastest"):
        return OldestFastest()
    if key == "delayed":
        return Delayed(arg or "p_min")
    if key in ("speedthreshold", "threshold"):
        return SpeedThreshold(float(arg or 2.0))
    if key == "slf":
        return SLF()
    if key == "delayedslf":
        return DelayedSLF(float(arg or 1.0))
    if key in ("staggered", "staggereddelayedslf"):
        return StaggeredDelayedSLF(arg or "half:1")
    raise ValueError(f"unknown policy {spec!r}")


# Policies for the heterogeneous-speed model (v1/v2).
DEFAULT_POLICIES = ["FCFS", "RandomIdle", "OldestFastest", "Delayed:p_min", "Delayed:sqrt", "SpeedThreshold:2"]
# Baselines of the declared-limit model (docs/problem_definition.md, section 6).
LIMIT_POLICIES = ["FCFS", "SLF", "Delayed:p_min", "DelayedSLF"]
