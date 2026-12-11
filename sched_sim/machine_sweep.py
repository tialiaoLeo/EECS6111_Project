"""How the competitive ratio depends on the number of machines m (docs/notes/multi_machine_ratio.md).

For each m and each rule, this script builds the lower-bound instances used in the proofs and
reports ALG / OPT, where OPT is exact or the cost of an explicit feasible schedule (so every
reported ratio is a certified lower bound on the rule's competitive ratio).

Rules:
  Rule1        DelayedSLF(1/sqrt(lam)): every machine waits until t >= u_j / sqrt(lam).
  Rule2(half)  StaggeredDelayedSLF('half:1'): floor(m/2) machines never wait, the rest wait until t >= u_j.
  caut1        StaggeredDelayedSLF('cautious1:1'): m - 1 never-waiting machines, 1 waiting machine.
  grdy1        StaggeredDelayedSLF('greedy1:1'): 1 never-waiting machine, m - 1 waiting machines.

Families (each matches one theorem of the note):
  batch        Theorem 3: adaptive same-limit batch at t = 0; -> sqrt(lam) for every algorithm.
  short_trap   Theorem 2: one job u = lam, p = 1; Rule1 pays 1 + sqrt(lam).
  block        Theorem 2: m long jobs, then many tiny jobs just after the last one starts; Rule1 -> 1 + sqrt(lam).
  lock_batch   Theorem 4: occupy the g never-waiting machines, then an adaptive same-limit batch;
               two-group rules -> (m / c) * sqrt(lam).
  overest      Theorem 5: occupy the g never-waiting machines until t = lam, then k ~ sqrt(2 g m lam)
               jobs with u = lam, p = 1; two-group rules -> 1 + sqrt(m * lam / (2 g)) as lam grows.

Run:  python -m sched_sim.machine_sweep [--ms 1 2 3 4 6 8 12 16] [--lam 64] [--out results]
"""

from __future__ import annotations

import argparse
import csv
import math
import time
from pathlib import Path

from .model import Instance
from .multi_sweep import EPS_ARRIVAL, _instance, _lock_batch_opt_ub, _start_order, exact_two_size_trap_opt, m_batch, m_trap
from .policies import DelayedSLF, Policy, StaggeredDelayedSLF
from .simulator import simulate


def slf_cost(sizes: list[float]) -> float:
    """One machine, jobs in the given (limit) order: sum_j (n - j + 1) * p_j."""
    n = len(sizes)
    return sum((n - i) * p for i, p in enumerate(sizes))


def spt_cost(sizes: list[float]) -> float:
    """One machine, best order (shortest first)."""
    return slf_cost(sorted(sizes))


def two_level_ratio(n_long: int, n_short: int, lam: float) -> float:
    """SLF / SPT on one machine for n_long jobs of size lam placed before n_short jobs of size 1."""
    a, b = n_long, n_short
    slf = lam * a * (a + 1) / 2 + lam * a * b + b * (b + 1) / 2
    spt = b * (b + 1) / 2 + a * b + lam * a * (a + 1) / 2
    return slf / spt


def greedy_count(policy: Policy, m: int, lam: float) -> int:
    """Number of machines that start a long job at t = 0 when m long jobs arrive at t = 0."""
    big = 1000.0 * lam
    s = simulate(_instance([(0.0, big, big)] * m, m, lam, "greedy_probe"), policy)
    return sum(1 for a in s.assignments.values() if a.start <= 1e-9)


def short_trap(policy: Policy, m: int, lam: float) -> Instance:
    return _instance([(0.0, 1.0, lam)], m, lam, "short_trap", opt=1.0)


def block(policy: Policy, m: int, lam: float, k_per_machine: int = 100) -> Instance:
    return m_trap(policy, m, lam, k=min(1500, k_per_machine * m))


def batch(policy: Policy, m: int, lam: float, k: int = 6) -> Instance:
    return m_batch(policy, m, lam, k=k)


def lock_batch(policy: Policy, m: int, lam: float, max_jobs: int | None = None) -> Instance | None:
    """g lock jobs take the g never-waiting machines; then a batch with limit lam arrives.

    The first a*c batch jobs started are long (p = lam), the other b*c are short (p = 1), with
    b ~ sqrt(lam) * a. The locks last until every batch job has started, so only the c waiting
    machines ever serve the batch. Returns None if no machine or every machine starts a job at 0.

    OPT pays about g * m / (c^2 * a) of its batch cost again for the locks, so splits with few
    waiting machines need a larger batch before the ratio approaches (m / c) * sqrt(lam).
    """
    g = greedy_count(policy, m, lam)
    c = m - g
    if not 1 <= g < m:
        return None
    if max_jobs is None:
        max_jobs = 1500 if 2 * c >= m else 6000
    a = max(2, int(max_jobs / (c * (1 + math.sqrt(lam)))))
    b = max(1, round(math.sqrt(lam) * a))
    n_long, n_short = a * c, b * c
    n_batch = n_long + n_short
    lock = 2.0 * lam + (n_long * lam + n_short) / c + 10.0
    head = [(0.0, lock, lock)] * g
    probe = _instance(head + [(EPS_ARRIVAL, lam, lam)] * n_batch, m, lam, "lock_batch_probe")
    order = [j for j in _start_order(probe, policy) if j >= g]
    long_ids = set(order[:n_long])
    sizes = [lam if (g + i) in long_ids else 1.0 for i in range(n_batch)]
    opt_ub = _lock_batch_opt_ub(m, g, lock, EPS_ARRIVAL, sizes)
    rows = head + [(EPS_ARRIVAL, p, lam) for p in sizes]
    return _instance(rows, m, lam, "lock_batch", opt=opt_ub)


def overest(policy: Policy, m: int, lam: float) -> Instance | None:
    """g lock jobs of length lam on the never-waiting machines; k ~ sqrt(2 g m lam) jobs with
    u = lam, p = 1 at t = eps. Waiting machines (threshold 1) may start them only at t = lam."""
    g = greedy_count(policy, m, lam)
    if not 1 <= g < m:
        return None
    k = max(1, round(math.sqrt(2.0 * g * m * lam)))
    rows = [(0.0, lam, lam)] * g + [(EPS_ARRIVAL, 1.0, lam)] * k
    return _instance(rows, m, lam, "overest", opt=exact_two_size_trap_opt(m, g, lam, EPS_ARRIVAL, k))


def wait_or_block(policy: Policy, lam: float, k: int = 2000) -> tuple[float, float]:
    """Theorem 7 adversary on one machine. Returns (ratio forced, start time S of the probe job).

    A job with u = lam arrives at 0 and the policy starts it at S. Either it is short (p = 1, no
    other jobs: ratio 1 + S), or it is long (p = lam) and k tiny jobs (u = p = delta) arrive just
    after S: they wait until S + lam, while OPT runs them first (ratio about 1 + lam / S).
    """
    s = simulate(_instance([(0.0, lam, lam)], 1, lam, "wait_probe"), policy)
    start = s.assignments[0].start
    short = _instance([(0.0, 1.0, lam)], 1, lam, "wait", opt=1.0)
    best = simulate(short, policy).total_completion
    t = start + EPS_ARRIVAL
    if t < lam:
        delta = 1.0 / k**2
        rows = [(0.0, lam, lam)] + [(t, delta, delta)] * k
        inst = _instance(rows, 1, lam, "block_one", opt=delta * exact_two_size_trap_opt(1, 1, lam / delta, t / delta, k))
        best = max(best, simulate(inst, policy).total_completion / inst.meta["opt"])
    return best, start


FAMILIES = {
    "batch": batch,
    "short_trap": short_trap,
    "block": block,
    "lock_batch": lock_batch,
    "overest": overest,
}


def policies_for(m: int, lam: float) -> list[tuple[str, Policy]]:
    out: list[tuple[str, Policy]] = [("Rule1", DelayedSLF(lam ** -0.5))]
    if m >= 2:
        out.append(("Rule2(half)", StaggeredDelayedSLF("half:1")))
    if m >= 3:
        out += [("caut1", StaggeredDelayedSLF("cautious1:1")), ("grdy1", StaggeredDelayedSLF("greedy1:1"))]
    return out


def proved_bounds(label: str, m: int, lam: float) -> tuple[float, float]:
    """(proved lower bound, proved upper bound) on the competitive ratio, from the note.

    Lower bounds: Theorem 2 for Rule1, Theorem 4 for the two-group rules (Theorem 5 holds only in
    the limit lam -> infinity and is left out). Upper bounds: Theorem 1 and Theorem 6.
    """
    s = math.sqrt(lam)
    if label == "Rule1":
        return 1.0 + s, 1.0 + 2.0 * s
    g = {"Rule2(half)": m // 2, "caut1": m - 1, "grdy1": 1}[label]
    c = m - g
    lower = m / c * s
    upper = (1.0 if m * lam >= 2 * g else 2.0) + (m / min(g, c) + math.sqrt(2.0 * m / g)) * s
    return lower, upper


def run(ms: list[int], lam: float) -> list[dict]:
    rows: list[dict] = []
    for m in ms:
        for label, policy in policies_for(m, lam):
            res: dict[str, float | None] = {}
            for name, build in FAMILIES.items():
                inst = build(policy, m, lam)
                if inst is None:
                    res[name] = None
                    continue
                s = simulate(inst, policy)
                s.validate()
                res[name] = s.total_completion / inst.meta["opt"]
            found = {k: v for k, v in res.items() if v is not None}
            worst = max(found, key=found.get)
            lo, hi = proved_bounds(label, m, lam)
            rows.append(
                {
                    "m": m,
                    "lam": lam,
                    "policy": label,
                    **{k: ("" if v is None else round(v, 4)) for k, v in res.items()},
                    "worst": round(found[worst], 4),
                    "worst_family": worst,
                    "proved_lower": round(lo, 4),
                    "proved_upper": round(hi, 4),
                }
            )
    return rows


def plot(rows: list[dict], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    lam = rows[0]["lam"]
    s = math.sqrt(lam)
    ms_all = sorted({r["m"] for r in rows})
    styles = {
        "Rule1": ("o-", "tab:blue"),
        "Rule2(half)": ("s-", "tab:red"),
        "caut1": ("*-", "tab:pink"),
        "grdy1": ("v-", "tab:green"),
    }
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))

    ax = axes[0]
    for label, (style, color) in styles.items():
        pts = [(r["m"], r["worst"]) for r in rows if r["policy"] == label]
        if pts:
            ax.plot(*zip(*pts), style, color=color, linewidth=1.6, markersize=6, label=f"{label}: worst found")
    ax.axhline(s, color="k", linestyle=":", label=r"$\sqrt{\lambda}$: lower bound, every algorithm (Thm 3)")
    ax.axhspan(1 + s, 1 + 2 * s, color="tab:blue", alpha=0.12, label=r"Rule1 proved band $[1+\sqrt{\lambda},\,1+2\sqrt{\lambda}]$")
    ms_c = [m for m in ms_all if m >= 3]
    ax.plot(ms_c, [m * s for m in ms_c], "--", color="tab:pink", alpha=0.7, label=r"caut1 lower bound $m\sqrt{\lambda}$ (Thm 4)")
    ax.set_xlabel("number of machines m")
    ax.set_ylabel("competitive ratio (certified lower bound)")
    ax.set_yscale("log")
    ax.set_title(rf"Worst ratio found vs. m ($\lambda$ = {lam:g})")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper left")

    ax = axes[1]
    for label, (style, color) in styles.items():
        pts = [(r["m"], r["lock_batch"]) for r in rows if r["policy"] == label and r["lock_batch"] != ""]
        if pts:
            ax.plot(*zip(*pts), style, color=color, linewidth=1.4, markersize=6, label=f"{label}: lock_batch")
        pts = [(r["m"], r["overest"]) for r in rows if r["policy"] == label and r["overest"] != ""]
        if pts:
            ax.plot(*zip(*pts), style.replace("-", ":"), color=color, linewidth=1.2, markersize=5, alpha=0.8, label=f"{label}: overest")
    ms_2 = [m for m in ms_all if m >= 2]
    ax.plot(ms_2, [m / math.ceil(m / 2) * s for m in ms_2], "k-", linewidth=0.8, alpha=0.5, label=r"$(m/c)\sqrt{\lambda}$, half split")
    ax.plot(ms_c, [math.sqrt(m / 2) * s + 1 for m in ms_c], "k--", linewidth=0.8, alpha=0.5, label=r"$1+\sqrt{m\lambda/2}$, g = 1")
    ax.set_xlabel("number of machines m")
    ax.set_ylabel("ALG / OPT")
    ax.set_yscale("log")
    ax.set_title("Two-group rules: the two adversaries of Theorems 4 and 5")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=7.5, loc="upper left")

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ms", type=int, nargs="+", default=[1, 2, 3, 4, 6, 8, 12, 16])
    ap.add_argument("--lam", type=float, default=64.0)
    ap.add_argument("--out", default="results")
    a = ap.parse_args()

    t0 = time.time()
    rows = run(a.ms, a.lam)
    out = Path(a.out) / (time.strftime("%Y%m%d-%H%M%S") + "-machine-sweep")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "machine_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    plot(rows, out / "machine_sweep.png")

    names = list(FAMILIES)
    hdr = f"{'m':>3} {'policy':<12} " + " ".join(f"{n:>11}" for n in names) + f" {'WORST':>8} {'proved':>17}"
    print(hdr)
    for r in rows:
        cells = " ".join(f"{'-':>11}" if r[n] == "" else f"{r[n]:>11.2f}" for n in names)
        print(f"{r['m']:>3} {r['policy']:<12} {cells} {r['worst']:>8.2f} [{r['proved_lower']:>6.2f}, {r['proved_upper']:>6.2f}]")
    print(f"\ndone in {time.time() - t0:.1f}s; wrote {out}")


if __name__ == "__main__":
    main()
