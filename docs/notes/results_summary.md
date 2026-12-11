# Results summary

*Status (2026-11-26): both proofs are checked step by step and on 3000 random instances with
exact OPT each. Nobody outside the project has reviewed them yet.*

## The problem in three lines

- Jobs arrive online on $m$ identical machines. No preemption. Minimize $\sum_j C_j$.
- Job $j$ shows a limit $u_j$. Its true time $p_j$ is hidden, with $u_j/\lambda \le p_j \le u_j$.
- We compare with OPT, which knows all jobs and all true times.

## What we know

| | ratio | needs $\lambda$? | machines |
| --- | --- | --- | --- |
| Lower bound, any deterministic algorithm (Ayalon and Cohen 2026) | $\sqrt{\lambda}$ | | any $m$ |
| **Rule 1:** everybody waits a little | $\le 1 + 2\sqrt{\lambda}$ | yes | any $m$ |
| **Rule 2:** half of the machines wait | $\le 4\sqrt{\lambda} + 1$ (even $m$) | **no** | $m \ge 2$ |
| Rule 1 in experiments (one machine) | $1 + \sqrt{\lambda}$ | | $m = 1$ |

So both rules are within a small constant factor of the best possible ratio.

The first row is a **lower** bound (no algorithm does better); the other bounds are **upper** bounds
(the rule never does worse). Fact B below is now proved, and the dependence on the number of machines
$m$ is worked out, in `multi_machine_ratio.md`: the best ratio is between $\sqrt{\lambda}$ and
$1 + 2\sqrt{\lambda}$ for every $m$, and Rule 1's ratio is at least $1 + \sqrt{\lambda}$ for every $m$.

Both rules use the same order: among the jobs that are allowed to start, a free machine takes
the one with the **smallest limit**. They differ only in when a job is allowed to start.

Both proofs use two facts about OPT:

- **Fact A.** $\mathrm{OPT} \ge \sum_j (r_j + p_j)$. No job can finish before $r_j + p_j$.
- **Fact B.** Run all jobs in limit order on one machine, as if they all arrived at time 0.
  The cost is at most $\sqrt{\lambda}\cdot m \cdot \mathrm{OPT}$.
  (Limit order costs at most $\sqrt{\lambda}$ times the best order: Ayalon and Cohen, and Lemma 2 of
  `multi_machine_ratio.md`. The best order on one machine costs at most $m$ times OPT.)

---

## Rule 1: everybody waits a little

**Rule.** Job $j$ may start when the **clock** reaches $u_j/\sqrt{\lambda}$.
(The clock, not the time the job has waited. A job that arrives late may start at once.)
Example: $\lambda = 4$. A job with limit 8 may start at time 4 or later.

**Result.** $\mathrm{ALG} \le (1 + 2\sqrt{\lambda})\,\mathrm{OPT}$, on any number of machines.

**Why.** Write $\alpha = 1/\sqrt{\lambda}$. Cut the waiting of job $j$ at the time
$T_j = \max\big(\alpha u_j,\ (1 + 1/\alpha)\, r_j\big)$.

*Before $T_j$.* This part is cheap: $T_j + p_j \le (1 + \sqrt{\lambda})(r_j + p_j)$.

- If $T_j = \alpha u_j$: the job waits for its threshold, at most
  $\alpha \lambda\, p_j = \sqrt{\lambda}\, p_j$. ("A short job waits too long.")
- If $T_j = (1 + 1/\alpha)\, r_j$: this is $(1 + \sqrt{\lambda})\, r_j$.

*After $T_j$.* **Every machine is busy with a job that comes before $j$ in limit order.**

1. Job $j$ is allowed to start, so no machine is idle.
2. A job that started before $j$ arrived is already finished: it started at some time
   $s \ge \alpha u_k$, so it runs at most $u_k \le s/\alpha$ and ends by $(1 + 1/\alpha)\, s < T_j$.
   ("A started job blocks others", but only for a bounded time.)
3. A job that started after $j$ arrived was chosen while $j$ was waiting, so it has a smaller limit.

So this part of the waiting is at most (sizes of the jobs before $j$ in limit order) $/\,m$.
Summed over all jobs, Fact B bounds it by $\sqrt{\lambda}\cdot\mathrm{OPT}$.

*Adding up*, with Fact A:
$$\mathrm{ALG} \le (1 + \sqrt{\lambda}) \sum_j (r_j + p_j) + \sqrt{\lambda}\,\mathrm{OPT} \le (1 + 2\sqrt{\lambda})\,\mathrm{OPT}.$$

For any other threshold $\alpha$, the same argument gives
$\max(1 + 1/\alpha,\ 1 + \alpha\lambda) + \sqrt{\lambda}$.

---

## Rule 2: half of the machines wait

**Rule** ($m \ge 2$). Split the machines into two groups.

- **Greedy** machines ($\lfloor m/2 \rfloor$ of them) never wait.
- **Cautious** machines (the rest) start job $j$ only when the clock reaches $u_j$.

**Result.** $\mathrm{ALG} \le (4\sqrt{\lambda} + 1)\,\mathrm{OPT}$ for even $m$, and the rule does
not need to know $\lambda$. (For odd $m$ the constant is a little larger.)

**Idea.** Rule 1 must balance two dangers with one number $\alpha$. Rule 2 gives each danger its
own machines:

- A job with a large limit that is really short does not wait: a greedy machine takes it.
- A long job cannot block everything: the cautious machines start a job only at time $\ge u_j$,
  so it runs at most as long as the time that has already passed.

**Why.** Cut the waiting of job $j$ at $T_j = \max(u_j,\ 2 r_j)$.

*After $T_j$.* As in Rule 1 (with $\alpha = 1$), every **cautious** machine is busy with a job
before $j$ in limit order.

*Before $T_j$.* Every **greedy** machine is busy, because a greedy machine would take $j$ at once.
It runs either

- a job before $j$ in limit order, or
- a job that started before $j$ arrived (a "carry-in" job). There is at most one per greedy
  machine.

*Costs.*

- Jobs before $j$ in limit order, on both groups: each group has $m/2$ machines, so Fact B gives
  $2\sqrt{\lambda}\cdot\mathrm{OPT}$ in total.
- Carry-in jobs: at most $2\sqrt{\lambda}\cdot\mathrm{OPT}$. Reason: one long job on a greedy
  machine can delay many jobs that arrive during it. But those jobs have true times at least
  their limits$/\lambda$, so OPT also pays for them. Balancing the two gives $\sqrt{\lambda}$.
- The time $T_j$ itself: at most $2 r_j$ beyond the above, paid by Fact A.

Together: $4\sqrt{\lambda} + 1$. The full proof, with all cases, is in
`staggered_multi_machine_proof.md`. (It states $6\sqrt{\lambda} - 1$ because it uses a weaker,
self-contained version of Fact B.)

---

## Which rule is better?

| | Rule 1 | Rule 2 |
| --- | --- | --- |
| Proved bound | $1 + 2\sqrt{\lambda}$ | $4\sqrt{\lambda} + 1$ |
| Must know $\lambda$ | yes | no |
| Works on one machine | yes | no |
| Worst ratio found, $\lambda = 256$, $m = 2$ | 17.0 | 27.2 |
| Typical inputs (random, few jobs) | waits often | close to OPT |

Rule 1 has the better worst case. Rule 2 does not need $\lambda$ and wastes less time on easy
inputs.

## Small print

- **Without Ayalon and Cohen** (a 2026 preprint): replace $\sqrt{\lambda}$ in Fact B by
  $2\sqrt{\lambda} - 1$ (Lemma 3 of the full proof). Then Rule 1 gives $3\sqrt{\lambda}$ and
  Rule 2 gives $6\sqrt{\lambda} - 1$.
- **Checks.** Rule 1: 3000 random instances, $m$ = 1 to 3. Rule 2: 3000 random instances,
  $m$ = 2 to 4, several splits. $\lambda$ from 1 to 256, exact OPT. Every step of both proofs
  held for every job, and no ratio exceeded its bound.
- **Experiments.** One machine: `results/20261123-172154-alpha-sweep`. Several machines:
  `results/20261125-220833-multi-sweep`.

## What is open

1. **Is Rule 1 really $(1 + \sqrt{\lambda})$-competitive?** The proof pays for "before $T_j$"
   and "after $T_j$" separately. The experiments never find both bad at once.
2. **Between $\sqrt{\lambda}$ and $1 + \sqrt{\lambda}$:** is the extra 1 the true price of online
   arrivals?
3. **Machines with different speeds.** Nothing yet.
