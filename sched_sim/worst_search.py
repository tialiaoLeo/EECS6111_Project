"""Local search for bad inputs for Rule 1 (DelayedSLF(1/sqrt(lam))), with exact OPT.

Evidence for the conjecture in docs/notes/multi_machine_ratio.md (section 7) that Rule 1 is
exactly (1 + sqrt(lam))-competitive on every number of machines. Starting from random instances
(n <= max_n), it mutates release times, limits and sizes and keeps any change that does not lower
ALG / OPT.

Run:  python -m sched_sim.worst_search [--ms 1 2 3] [--lams 4 16 64 256] [--restarts 40] [--steps 400]
"""

from __future__ import annotations

import argparse
import math
import random

from .model import Instance, Job
from .offline import offline_opt
from .policies import DelayedSLF
from .simulator import simulate

Row = tuple[float, float, float]  # (release, limit, size)


def rule1_ratio(rows: list[Row], m: int, lam: float) -> float:
    jobs = [Job(i, r, p, (1.0,) * m, u) for i, (r, u, p) in enumerate(rows)]
    us = [u for _, u, _ in rows]
    inst = Instance(jobs, m, min(us) / lam, max(us), lam=lam)
    return simulate(inst, DelayedSLF(lam**-0.5)).total_completion / offline_opt(inst).total_completion


def _random_job(rnd: random.Random, lam: float) -> Row:
    u = math.exp(rnd.uniform(-3, 5))
    p = u * lam ** (-rnd.random()) if rnd.random() < 0.6 else rnd.choice([u, u / lam])
    r = 0.0 if rnd.random() < 0.5 else math.exp(rnd.uniform(-3, 5))
    return r, u, p


def _mutate(rows: list[Row], rnd: random.Random, lam: float, max_n: int) -> list[Row]:
    rows = list(rows)
    i = rnd.randrange(len(rows))
    r, u, p = rows[i]
    kind = rnd.randrange(5)
    if kind == 0:
        r = max(0.0, r * math.exp(rnd.gauss(0, 0.3)) + rnd.gauss(0, 0.05))
    elif kind == 1:
        f = math.exp(rnd.gauss(0, 0.3))
        u, p = u * f, p * f
    elif kind == 2:
        p = min(u, max(u / lam, p * math.exp(rnd.gauss(0, 0.3))))
    elif kind == 3 and len(rows) < max_n:
        return rows + [_random_job(rnd, lam)]
    elif kind == 4 and len(rows) > 1:
        rows.pop(i)
        return rows
    rows[i] = (r, u, p)
    return rows


def search(m: int, lam: float, restarts: int = 40, steps: int = 400, max_n: int = 7, seed: int = 0) -> tuple[float, list[Row]]:
    rnd = random.Random(seed)
    best, best_rows = 0.0, []
    for _ in range(restarts):
        cur = [_random_job(rnd, lam) for _ in range(rnd.randint(2, max_n - 1))]
        cur_r = rule1_ratio(cur, m, lam)
        for _ in range(steps):
            new = _mutate(cur, rnd, lam, max_n)
            new_r = rule1_ratio(new, m, lam)
            if new_r >= cur_r:
                cur, cur_r = new, new_r
        if cur_r > best:
            best, best_rows = cur_r, cur
    return best, best_rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ms", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--lams", type=float, nargs="+", default=[4, 16, 64, 256])
    ap.add_argument("--restarts", type=int, default=40)
    ap.add_argument("--steps", type=int, default=400)
    ap.add_argument("--max-n", type=int, default=7)
    a = ap.parse_args()
    print(f"{'m':>2} {'lam':>5} {'worst found':>12} {'1+sqrt(lam)':>12} {'1+2sqrt(lam)':>13}  jobs")
    for m in a.ms:
        for lam in a.lams:
            best, rows = search(m, lam, a.restarts, a.steps, a.max_n)
            s = math.sqrt(lam)
            print(f"{m:>2} {lam:>5g} {best:>12.4f} {1 + s:>12.4f} {1 + 2 * s:>13.4f}  {len(rows)}")


if __name__ == "__main__":
    main()
