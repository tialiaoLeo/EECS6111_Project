# Competitive ratio on $m$ machines, and how it depends on $m$

*Status (2026-12-10): proofs written by Tianpei's agent, checked by the tests in
`tests/test_machine_sweep.py` and by the sweep in `results/20261211-031547-machine-sweep`. Not yet
reviewed by anyone else. Section 6 states exactly which bounds are tight and which gap is still
open.*

## Answer first: is $1 + 2\sqrt{\lambda}$ a lower or an upper bound?

It is an **upper bound**. Rule 1 (`DelayedSLF(1/sqrt(lam))`) satisfies
$\mathrm{ALG}(I) \le (1 + 2\sqrt{\lambda}) \mathrm{OPT}(I)$ for **every** instance $I$ on any number
of machines, so its competitive ratio $\rho_{\text{Rule 1}} = \sup_I \mathrm{ALG}(I)/\mathrm{OPT}(I)$
is at most $1 + 2\sqrt{\lambda}$. The **lower** bound in `results_summary.md` is $\sqrt{\lambda}$: no
deterministic algorithm can have a ratio below it.

Until now, $1 + 2\sqrt{\lambda}$ relied on one cited fact ("limit order costs at most $\sqrt{\lambda}$
times the best order", Ayalon and Cohen). Lemma 2 below proves that fact, so the bound is now
self-contained. Theorem 3 proves the $\sqrt{\lambda}$ lower bound as well.

## Results

All results are for $m$ identical machines, jobs with $u_j/\lambda \le p_j \le u_j$, objective
$\sum_j C_j$, deterministic algorithms.

| | lower bound | upper bound | dependence on $m$ |
| --- | --- | --- | --- |
| Best possible algorithm $\rho^{\ast}(\lambda, m)$ | $\sqrt{\lambda}$ (Thm 3) | $1 + 2\sqrt{\lambda}$ (Thm 1) | **none**: $\Theta(\sqrt{\lambda})$ for every $m$ |
| Best possible algorithm, one machine | $1 + \sqrt{\lambda}$ (Thm 7) | $1 + 2\sqrt{\lambda}$ (Thm 1) | |
| Rule 1: all machines wait until $t \ge u_j/\sqrt{\lambda}$ | $1 + \sqrt{\lambda}$ (Thm 2) | $1 + 2\sqrt{\lambda}$ (Thm 1) | **none** |
| Two groups: $g$ never wait, $c = m - g$ wait until $t \ge u_j$ | $\frac{m}{c}\sqrt{\lambda}$ (Thm 4); $\approx \sqrt{\frac{m}{2g}}\sqrt{\lambda}$ for large $\lambda$ (Thm 5) | $1 + \left(\frac{m}{\min(g,c)} + \sqrt{\frac{2m}{g}}\right)\sqrt{\lambda}$ when $m\lambda \ge 2g$ (Thm 6) | only through $m/c$ and $m/g$ |
| Rule 2: half wait ($g = \lfloor m/2 \rfloor$), even $m$ | $2\sqrt{\lambda}$ | $4\sqrt{\lambda} + 1$ | **none** |
| One waiting machine ($c = 1$) | $m\sqrt{\lambda}$ | $\big(m + \sqrt{2m/(m-1)}\big)\sqrt{\lambda} + 1$ for $\lambda \ge 2$ | **linear in $m$** (tight) |
| One never-waiting machine ($g = 1$) | $\approx \sqrt{m/2} \sqrt{\lambda}$ | $(m + \sqrt{2m})\sqrt{\lambda} + 1$ | grows at least like $\sqrt{m}$ |

**In words.** The number of machines does not change the best possible ratio: it is between
$\sqrt{\lambda}$ and $1 + 2\sqrt{\lambda}$ for every $m$, a factor of at most $2 + 1/\sqrt{\lambda} \le 3$.
Rule 1 achieves this on every $m$, and an adversary forces it to at least $1 + \sqrt{\lambda}$ on
every $m$. The number of machines matters only if the rule treats machines differently. When only
a constant number of machines wait (or only a constant number never wait), the ratio grows without
bound as $m$ grows. To stay independent of $m$, a rule must keep a constant **fraction** of
machines in each group.

**Tightness** (Section 6). The order $\Theta(\sqrt{\lambda})$ is tight for every $m$. On one machine
no algorithm beats $1 + \sqrt{\lambda}$ (Theorem 7), which is exactly Rule 1's lower bound. For
two-group rules with at most half of the machines waiting, the lower and upper bounds share the
leading term $\frac{m}{c}\sqrt{\lambda}$ and differ by at most $2\sqrt{\lambda} + 1$. The one
remaining gap is Rule 1's additive $\sqrt{\lambda}$, between $1 + \sqrt{\lambda}$ and
$1 + 2\sqrt{\lambda}$. Every step of the proof is tight on its own, and all experiments point to
$1 + \sqrt{\lambda}$ (conjecture in Section 6.2).

![ratio vs m](../../results/20261211-031547-machine-sweep/machine_sweep.png)

*Left: the worst ratio found for each rule, for $\lambda = 64$ ($\sqrt{\lambda} = 8$) and
$m = 1, \dots, 16$. Every point is a certified lower bound on that rule's ratio (OPT is exact, or
the cost of an explicit schedule). Rule 1 stays at $9 = 1 + \sqrt{\lambda}$ for every $m$, inside
its proved band. With one waiting machine (`caut1`) the ratio follows $m\sqrt{\lambda}$. Right: the
two adversaries that hurt the two-group rules.*

---

## 0. Notation and three facts about OPT

The **limit order** $\prec$ sorts jobs by $(u_j, r_j, j)$; this is the order SLF uses. For a set of
jobs listed $j_1, j_2, \dots, j_n$, running them back to back on one machine in that order costs

```math
\mathrm{cost}_1(j_1, \dots, j_n) = \sum_{i=1}^n (n - i + 1)\, p_{j_i}.
```

Let $\mathrm{SLF}_1$ be this cost in limit order, and $\mathrm{SPT}_1$ the cost in the best order
(shortest true time first). $\mathrm{SPT}_m$ is the best cost on $m$ machines with all jobs
available at time 0. Write $P = \sum_j p_j$. Two identities are used repeatedly:

```math
\mathrm{SLF}_1 - P = \sum_j \sum_{k \prec j} p_k,
\qquad
\mathrm{SPT}_1 = \sum_{a} p_a + \sum_{\{a, b\}} \min(p_a, p_b).
```

**Lemma 1 (facts about OPT).**

- **(a)** $\mathrm{OPT} \ge \sum_j (r_j + p_j)$.
- **(b)** $\mathrm{OPT} \ge \mathrm{SPT}_m \ge \mathrm{SPT}_1 / m$.
- **(c)** Start at time $T$ with $m$ free machines, and give the jobs in a fixed order to the
  machine that becomes free first (list scheduling). Then $\sum_j C_j \le nT + (\mathrm{cost}_1 - P)/m + P$,
  where $\mathrm{cost}_1$ is the one-machine cost of the same order.

*Proof.* (a) No job finishes before $r_j + p_j$. (b) Setting every release time to 0 can only
lower OPT. Sort the sizes in decreasing order $q_0 \ge q_1 \ge \dots$; then
$\mathrm{SPT}_m = \sum_r (\lfloor r/m \rfloor + 1)  q_r$ and $\mathrm{SPT}_1 = \sum_r (r + 1)  q_r$,
and $\lfloor r/m \rfloor + 1 \ge (r + 1)/m$ for every $r$. (c) When the $i$-th job is placed, the
machine that is free first has load at most the average, so the job starts by
$T + \frac{1}{m}\sum_{i' < i} p_{i'}$ and ends by that plus $p_i$. Sum over $i$. $\square$

---

## 1. Limit order versus the best order (one machine)

**Lemma 2.** For any jobs with $u_j/\lambda \le p_j \le u_j$,
$\mathrm{SLF}_1 \le \sqrt{\lambda}\cdot\mathrm{SPT}_1$. The constant $\sqrt{\lambda}$ cannot be improved.

*Proof.* Number the jobs in limit order, so $u_1 \le u_2 \le \dots \le u_n$. For $a < b$,

```math
p_a \le u_a \le u_b \le \lambda\, p_b. \tag{1}
```

So the size vector $p = (p_1, \dots, p_n)$ lies in the cone
$K = \lbrace p \ge 0 : p_a \le \lambda p_b \text{ for all } a < b\rbrace $. We show
$R(p) = \mathrm{SLF}_1(p)/\mathrm{SPT}_1(p) \le \sqrt{\lambda}$ on all of $K \setminus \lbrace 0\rbrace $.
For $\lambda = 1$, (1) forces all sizes in limit order to be non-decreasing, so $\mathrm{SLF}_1 = \mathrm{SPT}_1$.
Assume $\lambda > 1$.

*Step 1: only the corners of $K$ matter.* $\mathrm{SLF}_1(p)$ is linear in $p$.
$\mathrm{SPT}_1(p)$ is the minimum over all orders of a linear function, so it is concave. Hence for
every $c \ge 0$ the set $\lbrace p : \mathrm{SLF}_1(p) - c \mathrm{SPT}_1(p) \le 0\rbrace $ is convex, i.e. $R$ is
quasi-convex. $R$ does not change when $p$ is scaled, so it is enough to maximize it over the
polytope $K \cap \lbrace \sum_j p_j = 1\rbrace $, and a quasi-convex function on a polytope attains its maximum
at a vertex. The vertices are the extreme rays of $K$.

*Step 2: the extreme rays of $K$ have two sizes.* Let $p$ be on an extreme ray. If $p_b = 0$, then
(1) gives $p_a = 0$ for all $a < b$, so the zero jobs form a prefix. They add nothing to either cost,
so drop them. On the remaining $k$ jobs, an extreme ray needs $k - 1$ linearly independent tight
constraints $p_a = \lambda p_b$. Each one links two jobs, so the graph of tight pairs must connect all
$k$ jobs. Along a tight pair the earlier job is exactly $\lambda$ times larger. So every size is
$v\lambda^\ell$ for some integer level $\ell$, and neighbours differ by one level. Suppose three
levels occur. Walk along the graph from a job at level $\ell$ to a job at level $\ell + 2$, and let
$w$ be the first job at level $\ell + 2$ on the walk. Its predecessor $y$ is at level $\ell + 1$,
and $y$'s predecessor $z$ is at level $\ell$. Since the earlier job of a tight pair is the larger
one, $w$ comes before $y$ and $y$ comes before $z$. So $w$ comes before $z$ with
$p_w = \lambda^2 p_z > \lambda p_z$, which violates (1). Hence an extreme ray uses at most two
sizes, $1$ and $\lambda$ after scaling.

*Step 3: two sizes.* Let there be $A$ jobs of size $\lambda$ and $B$ of size $1$. $\mathrm{SPT}_1$
depends only on $A$ and $B$. $\mathrm{SLF}_1$ is largest when all long jobs come first (swapping an
adjacent short-long pair to long-short raises the cost by $\lambda - 1$). Then

```math
\mathrm{SLF}_1 = \lambda\tfrac{A(A+1)}{2} + \lambda AB + \tfrac{B(B+1)}{2},
\qquad
\mathrm{SPT}_1 = \tfrac{B(B+1)}{2} + AB + \lambda\tfrac{A(A+1)}{2}.
```

With $s = \sqrt{\lambda}$, direct expansion gives

```math
s\,\mathrm{SPT}_1 - \mathrm{SLF}_1
= (s - 1)\Big[\tfrac{B(B+1)}{2} - sAB + s^2\tfrac{A(A+1)}{2}\Big]
= (s - 1)\Big[\tfrac{(B - sA)^2}{2} + \tfrac{B + s^2 A}{2}\Big] \ge 0.
```

*Tightness.* Take $B = sA$ (rounded) and let $A \to \infty$: the ratio is
$\frac{s^2(1 + s)}{s(1 + s)} + o(1) = s - o(1)$. $\square$

Together with Lemma 1(b), $\mathrm{SLF}_1 \le \sqrt{\lambda} \mathrm{SPT}_1 \le m\sqrt{\lambda} \mathrm{OPT}$.
This is "Fact B" of `results_summary.md`, now proved. It also replaces Lemma 3 ($2\sqrt{\lambda} - 1$)
in `staggered_multi_machine_proof.md`.

---

## 2. Upper bound on $m$ machines: Rule 1

**Rule 1 with threshold $\alpha > 0$ (`DelayedSLF(alpha)`).** Job $j$ may start once the clock
reaches $\alpha u_j$. A free machine never stays idle while an allowed job waits, and it takes the
allowed job that comes first in limit order. Rule 1 is $\alpha = 1/\sqrt{\lambda}$.

**Theorem 1.** On any number $m \ge 1$ of identical machines,

```math
\mathrm{ALG} \le \Big(\max\big(1 + \tfrac{1}{\alpha},\ 1 + \alpha\lambda\big) + \sqrt{\lambda}\Big)\,\mathrm{OPT}.
```

For $\alpha = 1/\sqrt{\lambda}$ this is $\mathrm{ALG} \le (1 + 2\sqrt{\lambda}) \mathrm{OPT}$.

*Proof.* Let $\gamma = \max(1 + 1/\alpha,\ 1 + \alpha\lambda)$. For each job put
$T_j = \max\big(\alpha u_j,\ (1 + 1/\alpha)  r_j\big)$. Since $S_j \le T_j + (S_j - T_j)_+$,

```math
C_j \le (T_j + p_j) + (S_j - T_j)_+. \tag{2}
```

*First term.* If $T_j = \alpha u_j$, then $T_j + p_j \le \alpha\lambda p_j + p_j \le (1 + \alpha\lambda)(r_j + p_j)$.
If $T_j = (1 + 1/\alpha) r_j$, then $T_j + p_j \le (1 + 1/\alpha)(r_j + p_j)$. Either way,
$T_j + p_j \le \gamma (r_j + p_j)$.

*Second term.* Fix $j$ with $S_j > T_j$ and a time $t \in [T_j, S_j)$. Job $j$ has arrived
($r_j \le T_j$), has not started, and is allowed ($t \ge \alpha u_j$). So **no machine is idle at
$t$**. Let $k$ be the job on any machine at time $t$.

- *$k$ did not start before $r_j$.* If $S_k < r_j$: $k$ was allowed at $S_k$, so $\alpha u_k \le S_k$
  and $p_k \le u_k \le S_k/\alpha$. Then $C_k \le (1 + 1/\alpha) S_k < (1 + 1/\alpha) r_j \le T_j \le t$,
  so $k$ is not running at $t$. Contradiction.
- *So $r_j \le S_k < S_j$ and $k \prec j$.* At time $S_k$, job $j$ was waiting. If $j$ was allowed
  then, the rule preferred $k$, so $k \prec j$. If not, $\alpha u_k \le S_k < \alpha u_j$, so
  $u_k < u_j$ and again $k \prec j$.

So during $[T_j, S_j)$ all $m$ machines run jobs that precede $j$ in limit order, and each such job
covers at most $p_k$ of this interval on one machine:

```math
m\,(S_j - T_j)_+ \le \sum_{k \prec j} p_k .
```

*Adding up.* Sum (2) over $j$ and use Lemma 1(a), the identity $\sum_j \sum_{k\prec j} p_k = \mathrm{SLF}_1 - P$,
Lemma 2, and Lemma 1(b):

```math
\mathrm{ALG} \le \gamma \sum_j (r_j + p_j) + \frac{\mathrm{SLF}_1 - P}{m}
\le \gamma\,\mathrm{OPT} + \frac{\sqrt{\lambda}\,\mathrm{SPT}_1}{m}
\le (\gamma + \sqrt{\lambda})\,\mathrm{OPT}. \qquad \square
```

**Where $m$ enters the proof.** Only in the second term. Waiting is shared by $m$ machines, giving
the factor $1/m$, and OPT's own advantage from $m$ machines is at most a factor $m$
($\mathrm{SPT}_1 \le m \mathrm{OPT}$). The two factors cancel exactly, so the bound is the same for
every $m$.

---

## 3. Lower bounds that hold for every $m$

### Theorem 2 (Rule 1 cannot do better on more machines)

For every $m \ge 1$ and $\alpha > 0$, the ratio of `DelayedSLF(alpha)` is at least
$\max(1 + \alpha\lambda,\ 1 + 1/\alpha)$. For Rule 1 this is $1 + \sqrt{\lambda}$, so for every $m$

```math
1 + \sqrt{\lambda} \;\le\; \rho_{\text{Rule 1}}(\lambda, m) \;\le\; 1 + 2\sqrt{\lambda}.
```

Also, $\alpha = 1/\sqrt{\lambda}$ minimizes both this lower bound and the bound of Theorem 1.

*Proof.* **A short job waits too long** (`short_trap`). One job with $r = 0$, $u = \lambda$, $p = 1$.
Rule 1 starts it at $\alpha\lambda$, so $\mathrm{ALG} = 1 + \alpha\lambda$ and $\mathrm{OPT} = 1$.
Extra machines do not help: the job waits for the clock, not for a machine.

**Long jobs block all machines** (`block`). Release $m$ jobs with $u = p = 1$ at time 0. All $m$
become allowed at $\alpha$ and start on the $m$ machines. At time $\alpha + \varepsilon$ release $K$
jobs with $u = p = \delta$. Every machine is busy until $1 + \alpha$, so
$\mathrm{ALG} \ge K(1 + \alpha)$. OPT can run the $K$ small jobs one after another on one machine
from $\alpha + \varepsilon$ and start the long jobs after them, so
$\mathrm{OPT} \le K(\alpha + \varepsilon + K\delta) + m(1 + \alpha + \varepsilon + K\delta)$. With
$\delta = 1/K^2$, $\varepsilon = 1/K$ and $K \to \infty$, the ratio tends to $(1 + \alpha)/\alpha$.
The adversary uses $m$ long jobs, one per machine, so this works for every $m$.

$\max(1 + \alpha\lambda, 1 + 1/\alpha)$ is smallest when $\alpha\lambda = 1/\alpha$, i.e.
$\alpha = 1/\sqrt{\lambda}$. $\square$

### Theorem 3 (no deterministic algorithm beats $\sqrt{\lambda}$, on any $m$)

For every $m \ge 1$, every deterministic online algorithm has ratio at least $\sqrt{\lambda}$, even if
it knows $\lambda$, $n$, and that all jobs arrive at time 0.

*Proof* (`batch`). Fix integers $a, b \ge 1$. At time 0 release $n = (a + b)m$ jobs, all with
$u = \lambda$. They look identical to the algorithm. The adversary decides the sizes **by start
order**: the first $A = am$ jobs to start are long ($p = \lambda$), the other $B = bm$ are short
($p = 1$).

*This is a valid fixed instance.* Run the algorithm with all sizes equal to $\lambda$ and record which
jobs are the first $A$ to start, at times up to $t^{\ast}$. Then fix the sizes as above. Up to time $t^{\ast}$
no short job has started, so none has finished, and the algorithm sees exactly the same information
as in the recorded run. Because it is deterministic, it makes the same decisions up to and including
$t^{\ast}$. So in the fixed instance the first $A$ jobs started are the long ones, and every short job
starts at time $\ge t^{\ast}$.

*ALG is large.* At time $t^{\ast}$ at most $m$ long jobs are running, so at least $A - m = (a - 1)m$ long
jobs have finished. That is $(a - 1)m\lambda$ units of work on $m$ machines, so
$t^{\ast} \ge (a - 1)\lambda$. The long jobs alone cost at least $\mathrm{SPT}_m$ of $A$ jobs of size
$\lambda$, which is $m\lambda\frac{a(a+1)}{2}$. Each short job starts after $t^{\ast}$, and $B$ unit jobs on
$m$ machines need completion times summing to at least $m\frac{b(b+1)}{2}$ beyond their start. So

```math
\mathrm{ALG} \ge m\Big[\lambda\tfrac{a(a+1)}{2} + \lambda b(a - 1) + \tfrac{b(b+1)}{2}\Big].
```

*OPT is small.* Every machine runs $b$ short jobs, then $a$ long jobs:

```math
\mathrm{OPT} \le m\Big[\tfrac{b(b+1)}{2} + ab + \lambda\tfrac{a(a+1)}{2}\Big].
```

Put $b = \lceil \sqrt{\lambda}  a \rceil$ and let $a \to \infty$. Writing $s = \sqrt{\lambda}$, the
ratio tends to $\frac{s^2/2 + s^3 + s^2/2}{s^2/2 + s + s^2/2} = \frac{s^2(1 + s)}{s(1 + s)} = s$.
The factor $m$ cancels, so the bound is the same for every $m$. $\square$

### Corollary (the best ratio does not depend on $m$)

For every $m \ge 1$ and $\lambda \ge 1$,

```math
\sqrt{\lambda} \;\le\; \rho^*(\lambda, m) \;\le\; 1 + 2\sqrt{\lambda},
```

so $\rho^{\ast}(\lambda, m) = \Theta(\sqrt{\lambda})$ with constants that do not depend on $m$.

### Theorem 7 (one machine: no deterministic algorithm beats $1 + \sqrt{\lambda}$)

For $m = 1$, every deterministic online algorithm has ratio at least $1 + \sqrt{\lambda}$. Hence

```math
1 + \sqrt{\lambda} \;\le\; \rho^*(\lambda, 1) \;\le\; 1 + 2\sqrt{\lambda},
```

and on one machine the lower bound for Rule 1 (Theorem 2) is the lower bound for every algorithm.
At $\lambda = 1$ this is the classical bound 2 of Hoogeveen and Vestjens.

*Proof* (`wait_or_block` in `machine_sweep.py`). At time 0 release one job $J$ with $u = \lambda$.
Until it starts, the algorithm sees nothing else, so it starts $J$ at a time $S$ that does not
depend on $p_J$ (if it never starts $J$, its cost is infinite). The adversary picks the worse of:

- **$J$ is short.** $p_J = 1$, no other jobs: $\mathrm{ALG} = S + 1$, $\mathrm{OPT} = 1$, ratio $1 + S$.
- **$J$ is long.** $p_J = \lambda$, and at time $S + \varepsilon$ release $K$ jobs with $u = p = \delta$.
  The machine is busy until $S + \lambda$, so $\mathrm{ALG} \ge K(S + \lambda)$. OPT can idle until
  $S + \varepsilon$, run the small jobs, then $J$:
  $\mathrm{OPT} \le K(S + \varepsilon + K\delta) + S + \varepsilon + K\delta + \lambda$. With
  $\delta = 1/K^2$, $\varepsilon = 1/K$ and $K \to \infty$, the ratio tends to $1 + \lambda/S$.

If $S \ge \lambda$, the first case already gives $1 + \lambda \ge 1 + \sqrt{\lambda}$. Otherwise the
ratio is at least $\max(1 + S,\ 1 + \lambda/S) \ge 1 + \sqrt{\lambda}$, with equality only at
$S = \sqrt{\lambda}$, which is exactly when Rule 1 starts $J$. $\square$

*Why this does not carry over to $m \ge 2$.* An algorithm can keep some machines free for the burst
of small jobs. At $\lambda = 1$, algorithms with ratio below 2 are known for identical parallel
machines (to our knowledge Sitters, IPCO 2010, gives 1.791), so "$1 + \sqrt{\lambda}$ for every algorithm" is false for
$m \ge 2$, at least at $\lambda = 1$. For $m \ge 2$ the exact best ratio depends on $m$ in its
lower-order term. Its order $\Theta(\sqrt{\lambda})$ does not.

---

## 4. When $m$ does matter: rules that treat machines differently

**Two-group rule $(g, c, \alpha)$** (`StaggeredDelayedSLF`). $g \ge 1$ machines never wait
(threshold 0); $c = m - g \ge 1$ machines start job $j$ only once $t \ge \alpha u_j$. Free waiting
machines choose first. Each machine takes the allowed waiting job that comes first in limit order.
`half:1` is $g = \lfloor m/2 \rfloor$, $\alpha = 1$; `cautious1:1` is $c = 1$; `greedy1:1` is $g = 1$.

Both adversaries below start the same way. At time 0 release $g$ **lock** jobs with $u = p = L$. A
waiting machine may not start them (it needs $t \ge \alpha L > 0$), so each never-waiting machine
starts one at time 0 and is busy until $L$.

### Theorem 4 (too few waiting machines)

For every $m \ge 2$, $g \ge 1$, $c \ge 1$ and $\alpha > 0$, the two-group rule has ratio at least
$\frac{m}{c}\sqrt{\lambda}$.

*Proof* (`lock_batch`). At time $\varepsilon < \alpha\lambda$ release a batch of $(a + b)c$ jobs, all
with $u = \lambda$. As in Theorem 3, the first $A = ac$ batch jobs to start are long ($p = \lambda$)
and the other $B = bc$ are short ($p = 1$). Let $W = A\lambda + B$ be the batch's total work, and
choose $L = \alpha\lambda + 1 + W/c$.

*Only the $c$ waiting machines serve the batch.* From time $\alpha\lambda$ on, every batch job is
allowed on a waiting machine. While a batch job waits, all $c$ waiting machines are busy, so every
batch job starts by $\alpha\lambda + W/c < L$. The never-waiting machines are busy with locks until
$L$, so they never take a batch job.

*ALG.* This is the setting of Theorem 3 on $c$ machines:
$\mathrm{ALG} \ge c\big[\lambda\tfrac{a(a+1)}{2} + \lambda b(a - 1) + \tfrac{b(b+1)}{2}\big]$.

*OPT.* Run the batch first, on all $m$ machines from $\varepsilon$, shortest first (Lemma 1(c)), then
the locks:
the batch ends by $\varepsilon + W/m + \lambda$, so

```math
\mathrm{OPT} \le \frac{1}{m}\,\mathrm{SPT}_1(\text{batch}) + (A + B)\varepsilon + W + g\big(\varepsilon + W/m + \lambda + L\big),
\qquad
\mathrm{SPT}_1(\text{batch}) = c^2\Big[\tfrac{b^2}{2} + ab + \lambda\tfrac{a^2}{2}\Big] + c\,\tfrac{b + \lambda a}{2}.
```

With $b = \lceil\sqrt{\lambda} a\rceil$, ALG and $\mathrm{SPT}_1(\text{batch})$ grow like $a^2$, while
$W$, $L$ and every other term of OPT grow only like $a$. As $a \to \infty$,

```math
\frac{\mathrm{ALG}}{\mathrm{OPT}} \to
\frac{c\,\lambda(1 + \sqrt{\lambda})}{\frac{c^2}{m}\sqrt{\lambda}(1 + \sqrt{\lambda})}
= \frac{m}{c}\sqrt{\lambda}. \qquad \square
```

The idea: the rule lets the adversary hold the never-waiting machines, so the batch is effectively
scheduled on only $c$ of the $m$ machines, while OPT uses all $m$. With $c = 1$ this costs a factor
$m$. Already at $\lambda = 1$ the bound is $m/c$ (the `burst_kt` family of `multi_sweep.py`).

*How large the batch must be.* OPT's lock cost is about $\frac{gm}{c^2 a}$ times its batch cost. For
$c = 1$ and large $m$ the batch needs $a \gg m^2$ before the ratio gets close to $m\sqrt{\lambda}$.
Measured for `caut1`, $\lambda = 64$:

| $m$ | limit $m\sqrt{\lambda}$ | 1500 jobs | 3000 jobs | 6000 jobs |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 64 | 46.0 | 53.6 | 58.3 |
| 16 | 128 | 50.1 | 72.0 | 92.1 |

### Theorem 5 (too few never-waiting machines)

Fix $m$, $g$ and $\alpha$. As $\lambda \to \infty$, the two-group rule has ratio at least
$(1 - o(1))\Big(1 + \sqrt{\tfrac{m\alpha}{2g}} \sqrt{\lambda}\Big)$.

*Proof* (`overest`). Let $\Lambda = \alpha\lambda$ and lock length $L = \Lambda$. At time
$\varepsilon$ release $K = \lceil\sqrt{2gm\Lambda} \rceil$ jobs with $u = \lambda$ and $p = 1$: short
jobs that look long. The waiting machines may start them only at $\Lambda$, and the never-waiting
machines are locked until $\Lambda$. So nothing starts before $\Lambda$, and

```math
\mathrm{ALG} \ge K\Lambda + \frac{K^2}{2m} + g\Lambda.
```

OPT runs the $K$ jobs on all $m$ machines from $\varepsilon$, then the locks:
$\mathrm{OPT} \le \frac{K^2}{2m} + g\Lambda + K(1 + \varepsilon + g/m) + g(1 + \varepsilon)$.
Since $\frac{K^2}{2m} \approx g\Lambda$,

```math
\frac{\mathrm{ALG}}{\mathrm{OPT}} \ge \frac{\Lambda\sqrt{2gm\Lambda} + 2g\Lambda}{2g\Lambda + O(\sqrt{gm\Lambda})}
= \frac{1 + \sqrt{m\Lambda/(2g)}}{1 + O\big(\sqrt{m/(g\Lambda)}\big)}. \qquad \square
```

With $g = 1$ and $\alpha = 1$ this is about $\sqrt{m/2}\cdot\sqrt{\lambda}$: no bound of the form
$C\sqrt{\lambda}$ with $C$ independent of $m$ holds for `greedy1:1`.

### Theorem 6 (upper bound for two groups)

For the two-group rule $(g, c, \alpha)$ on $m \ge 2$ machines,

```math
\frac{\mathrm{ALG}}{\mathrm{OPT}} \le 1 + \frac{m}{\min(g, c)}\sqrt{\lambda} + \sqrt{\frac{2m\alpha}{g}}\sqrt{\lambda} + \max\Big(0,\ \frac{1}{\alpha} - \sqrt{\frac{m\alpha\lambda}{2g}}\Big).
```

For $\alpha = 1$ and $m\lambda \ge 2g$ (always true when $g \le m/2$) the last term is 0. For `half:1`
and even $m$ this gives $4\sqrt{\lambda} + 1$.

*Proof.* Take the proof of Theorem 1 in `staggered_multi_machine_proof.md` (Claim 1, Lemma 1,
Claim 2, Lemma 2, Lemma 4; we rechecked each step) and replace its Lemma 3
($\mathrm{SLF}_1 \le (2\sqrt{\lambda} - 1)\mathrm{SPT}_1$) by Lemma 2 above. Its assembly then reads

```math
\mathrm{ALG} \le \Big(1 + \tfrac{1}{\alpha}\Big)\mathrm{OPT} - \tfrac{1}{\alpha}P
+ \tfrac{m}{\min(g,c)}\sqrt{\lambda}\,\mathrm{OPT}
+ \tfrac{\eta}{2g}P + \tfrac{m\alpha\lambda}{\eta}\mathrm{OPT}.
```

With $\eta = \sqrt{2gm\alpha\lambda}$, both $\frac{\eta}{2g}$ and $\frac{m\alpha\lambda}{\eta}$ equal
$\sqrt{m\alpha\lambda/(2g)}$. If $\frac{\eta}{2g} \ge \frac{1}{\alpha}$, bound
$(\frac{\eta}{2g} - \frac{1}{\alpha})P \le (\frac{\eta}{2g} - \frac{1}{\alpha})\mathrm{OPT}$; otherwise drop
this non-positive term. Both cases give the stated bound. $\square$

### What this says about $m$

| split | proved ratio | as $m \to \infty$ |
| --- | --- | --- |
| $g, c \ge \theta m$ (constant fraction) | between $\frac{m}{c}\sqrt{\lambda} \ge \sqrt{\lambda}$ and $2 + \big(\frac{1}{\theta} + \sqrt{2/\theta}\big)\sqrt{\lambda}$ | stays $\Theta(\sqrt{\lambda})$ |
| half split, even $m$ | $[2\sqrt{\lambda},\ 4\sqrt{\lambda} + 1]$ | constant |
| $c = 1$ | $[m\sqrt{\lambda},\ (m + 2)\sqrt{\lambda} + 2]$ for $m \ge 3$ | $\sim m\sqrt{\lambda}$, linear |
| $g = 1$ | at least $\approx\sqrt{m/2} \sqrt{\lambda}$ (large $\lambda$), at most $(m + \sqrt{2m})\sqrt{\lambda} + 1$ | unbounded |

A rule that is good for every $m$ must keep a constant fraction of machines in each role. Rule 1 (all
machines alike) and the half split both do; their bounds do not depend on $m$ at all.

---

## 5. Experiment (`python -m sched_sim.machine_sweep --lam 64`)

`sched_sim/machine_sweep.py` builds the instance of each theorem for each $m$ and rule, and reports
ALG / OPT with OPT exact or the cost of an explicit schedule. Every number is therefore a certified
lower bound on that rule's ratio. $\lambda = 64$, so $\sqrt{\lambda} = 8$, $1 + \sqrt{\lambda} = 9$,
$1 + 2\sqrt{\lambda} = 17$. "–" means the family does not apply (Rule 1 has no never-waiting machine).

| $m$ | rule | batch | short_trap | block | lock_batch | overest | worst | proved interval |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Rule1 | 7.62 | 9.00 | 8.34 | – | – | 9.00 | [9, 17] |
| 4 | Rule1 | 7.62 | 9.00 | 8.40 | – | – | 9.00 | [9, 17] |
| 16 | Rule1 | 7.62 | 9.00 | 8.38 | – | – | 9.00 | [9, 17] |
| 2 | half | 7.89 | 1.00 | 1.00 | 15.73 | 8.05 | 15.73 | [16, 33] |
| 4 | half | 7.89 | 1.00 | 1.00 | 15.48 | 8.05 | 15.48 | [16, 33] |
| 16 | half | 7.89 | 1.00 | 1.01 | 14.02 | 8.05 | 14.02 | [16, 33] |
| 4 | caut1 | 7.63 | 1.00 | 1.00 | 31.27 | 6.72 | 31.27 | [32, 46.1] |
| 8 | caut1 | 7.54 | 1.00 | 1.00 | 58.31 | 6.28 | 58.31 | [64, 77.1] |
| 16 | caut1 | 7.50 | 1.00 | 1.00 | 92.10 | 6.09 | 92.10 | [128, 140.7] |
| 4 | grdy1 | 8.25 | 1.00 | 1.01 | 10.60 | 10.98 | 10.98 | [10.7, 55.6] |
| 8 | grdy1 | 8.46 | 1.00 | 1.01 | 9.21 | 14.81 | 14.81 | [9.1, 97] |
| 16 | grdy1 | 8.57 | 1.00 | 1.01 | 8.81 | 19.80 | 19.80 | [8.5, 174.3] |

Full table for $m \in \lbrace 1, 2, 3, 4, 6, 8, 12, 16\rbrace $: `results/20261211-031547-machine-sweep/machine_sweep.csv`.

- **Rule 1** gives the same numbers for every $m$. `short_trap` reaches $1 + \sqrt{\lambda}$ exactly,
  and `batch` approaches $\sqrt{\lambda}$.
- **Half split** stays near $2\sqrt{\lambda} = 16$ for every $m$ (Theorem 4 with $m/c = 2$). It falls
  slightly below 16 because the batch is finite.
- **`caut1`** grows linearly, following $m\sqrt{\lambda}$. At large $m$ it lags the limit only because
  of batch size (table in Theorem 4).
- **`grdy1`** grows with $m$ through `overest`: $10.98 \to 14.81 \to 19.80$, against the asymptotic
  $1 + \sqrt{m\lambda/2} = 12.3,\ 17,\ 23.6$. A "lower bound" below the worst found value for
  `grdy1` is expected, since the proved interval uses only Theorem 4. Theorem 5 is a limit in
  $\lambda$.
- Every value lies below the proved upper bound (checked in `tests/test_machine_sweep.py`).

---

## 6. How tight are the bounds?

### 6.1 What is proved tight

| statement | lower | upper | gap |
| --- | --- | --- | --- |
| Best ratio $\rho^{\ast}(\lambda, m)$, every $m$ | $\sqrt{\lambda}$ (Thm 3) | $1 + 2\sqrt{\lambda}$ (Thm 1) | factor $\le 2 + 1/\sqrt{\lambda} \le 3$; order $\Theta(\sqrt{\lambda})$ is tight |
| Best ratio, one machine | $1 + \sqrt{\lambda}$ (Thm 7) | $1 + 2\sqrt{\lambda}$ (Thm 1) | additive $\sqrt{\lambda}$ |
| Rule 1, every $m$ | $1 + \sqrt{\lambda}$ (Thm 2) | $1 + 2\sqrt{\lambda}$ (Thm 1) | additive $\sqrt{\lambda}$ |
| Any uniform threshold `DelayedSLF(alpha)`, every $m$ | $\max(1 + \alpha\lambda, 1 + \frac{1}{\alpha}) \ge 1 + \sqrt{\lambda}$ (Thm 2) | $\max(1 + \alpha\lambda, 1 + \frac{1}{\alpha}) + \sqrt{\lambda}$ (Thm 1) | additive $\sqrt{\lambda}$; $\alpha = 1/\sqrt{\lambda}$ is optimal for both |
| Two groups with $c \le g$ (at most half wait) | $\frac{m}{c}\sqrt{\lambda}$ (Thm 4) | $\big(\frac{m}{c} + \sqrt{\frac{2m}{g}}\big)\sqrt{\lambda} + 1 \le \big(\frac{m}{c} + 2\big)\sqrt{\lambda} + 1$ (Thm 6) | additive $2\sqrt{\lambda} + 1$ |
| One waiting machine ($c = 1$) | $m\sqrt{\lambda}$ | $(m + 2)\sqrt{\lambda} + 2$ | upper / lower $\to 1$ as $m \to \infty$ |

For the two-group row, $c \le g$ gives $\min(g, c) = c$, and $g \ge m/2$ gives $\sqrt{2m/g} \le 2$.
So the lower and upper bounds have the same leading term $\frac{m}{c}\sqrt{\lambda}$ and differ by at
most $2\sqrt{\lambda} + 1$. In particular, the dependence on $m$ found in Section 4 is exact, not an
artifact of the proof.

**Every step of Theorem 1 is tight on its own.** So the bound $1 + 2\sqrt{\lambda}$ cannot be
improved by sharpening any single inequality:

| step | inequality | instance where it is (asymptotically) an equality |
| --- | --- | --- |
| first term | $T_j + p_j \le (1 + \sqrt{\lambda})(r_j + p_j)$ | `short_trap`: $r = 0$, $u = \lambda$, $p = 1$ |
| Lemma 1(a) | $\mathrm{OPT} \ge \sum_j (r_j + p_j)$ | `short_trap` (one job) |
| second term | $m(S_j - T_j)_+ \le \sum_{k \prec j} p_k$ | `batch`: all machines busy with earlier jobs until $j$ starts |
| Lemma 2 | $\mathrm{SLF}_1 \le \sqrt{\lambda} \mathrm{SPT}_1$ | two sizes, long first, $B = \sqrt{\lambda}A$, $A \to \infty$ |
| Lemma 1(b) | $\mathrm{SPT}_1 \le m \mathrm{OPT}$ | `batch` with $n/m \to \infty$ |

Rule 1 loses the full $1 + 2\sqrt{\lambda}$ only if one instance makes **both** terms tight at once.
The first term is tight only for jobs that wait for the clock (short jobs with large limits) and
that OPT runs immediately. The second is tight only for long queues. Closing the gap needs an
argument that charges both terms to OPT jointly. That argument is missing.

### 6.2 Conjecture: Rule 1 is exactly $(1 + \sqrt{\lambda})$-competitive

Evidence:

- Every adversarial family here and in `multi_sweep.py` / `alpha_sweep.py` gives Rule 1 at most
  $1 + \sqrt{\lambda}$, for $m$ up to 16 and $\lambda$ up to 256.
- Putting the waiting trap and the batch together (a batch of jobs with limit $\lambda$ at time 0,
  which Rule 1 holds back until $\sqrt{\lambda}$) gives at most $1 + \sqrt{\lambda}$, maximized by the
  single job.
- A local search with exact OPT (`python -m sched_sim.worst_search`, up to 7 jobs, 40 restarts of
  400 steps each; output in `results/20261211-033500-worst-search/`) finds exactly
  $1 + \sqrt{\lambda}$ and never more, for $m = 1, 2, 3$ and $\lambda = 4, 16, 64, 256$. Its limit:
  it only looks at small instances, and the batch effect needs many jobs.
- At $\lambda = 1$ on one machine the conjecture holds: Rule 1 is then delayed SPT, which is
  2-competitive (Hoogeveen and Vestjens). For parallel machines a delayed-SPT rule of this kind is
  known to be 2-competitive (Lu, Sitters and Stougie, 2003). We have not checked that their rule is
  exactly Rule 1.

If the conjecture holds, then on one machine $\rho^{\ast}(\lambda, 1) = 1 + \sqrt{\lambda}$ exactly
(Theorem 7), and Rule 1 is an optimal deterministic algorithm.

## 7. What is still open

1. **Prove the conjecture**, i.e. close the additive gap $\sqrt{\lambda}$ for Rule 1 (Section 6.2).
2. **Best ratio for $m \ge 2$.** It lies between $\sqrt{\lambda}$ and $1 + 2\sqrt{\lambda}$. For
   $\lambda = 1$ it is below 2, so the "$+1$" of the one-machine bound is not forced for $m \ge 2$.
   Can an algorithm that keeps some machines free reach $\sqrt{\lambda} + o(\sqrt{\lambda})$?
3. **Half split** ($c = g$): between $2\sqrt{\lambda}$ and $4\sqrt{\lambda} + 1$.
   **`greedy1:1`**: between about $\sqrt{m/2} \sqrt{\lambda}$ and $m\sqrt{\lambda}$.
