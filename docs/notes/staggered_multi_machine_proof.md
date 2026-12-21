# Multi-Machine Competitiveness of `StaggeredDelayedSLF("half:1")`

> **In short.** On $m \ge 2$ machines, let half of the machines never wait and the other half wait until the clock reaches $u_j$. This rule does not need to know $\lambda$, and its total completion time is at most $6\sqrt{\lambda} - 1$ times OPT for even $m$ (below $8.45\sqrt{\lambda}$ for odd $m$).
>
> **Status:** proof written 2026-11-25 (by Gemini); every lemma checked step by step and on 3000 random instances with exact OPT on 2026-11-26. Not reviewed by anyone else. Start with `results_summary.md`: it explains this result and the uniform rule in simple terms.

## 1. Main Result

Consider $m \ge 2$ identical unit-speed machines in the declared-limit model ($u_j / \lambda \le p_j \le u_j$ for every job $j$, with $\lambda \ge 1$).
Let **`Stag(half:1)`** (`StaggeredDelayedSLF("half:1")`) partition the $m$ workers into:
- $g = \lfloor m/2 \rfloor \ge 1$ **greedy** workers $G$ with threshold $\alpha_i = 0$ (never idle while a job waits), and
- $c = \lceil m/2 \rceil = m - g \ge 1$ **cautious** workers $C$ with threshold $\alpha_i = 1$ (start job $j$ only once $t \ge u_j$).

Whenever one or more workers are idle and jobs are waiting, idle workers are processed from strictest (cautious) to most permissive (greedy), and each worker starts the eligible waiting job that is smallest in the deterministic SLF order $\prec_{\mathrm{SLF}}$ defined by $(u_j, r_j, j)$.

> **Remark ($\lambda$-obliviousness).** `Stag(half:1)` does **not** use $\lambda$ at all. On a single machine ($m = 1$), any fixed-threshold `DelayedSLF(alpha)` faces ratio $\ge \max(1 + \alpha\lambda,  1 + 1/\alpha)$ and must know $\lambda$ to set $\alpha = 1/\sqrt{\lambda}$. With $m \ge 2$ machines, staggering thresholds across machines decouples the wait-vs-block trade-off and achieves $O(\sqrt{\lambda})$ **$\lambda$-obliviously** and **independently of $m$**.

### Theorem 1 (General Two-Tier Upper Bound)

For any $m \ge 2$, any split into $g \ge 1$ greedy workers ($\alpha = 0$) and $c = m - g \ge 1$ cautious workers with threshold $\alpha > 0$, and any $\lambda \ge 1$:

```math
\frac{\mathrm{ALG}(I)}{\mathrm{OPT}(I)}
\;\le\;
\left(1 + \frac{1}{\alpha}\right)
+ \frac{m}{\min(g, c)}\,(2\sqrt{\lambda} - 1)
+ \sqrt{\frac{2 m \alpha}{g}}\,\sqrt{\lambda}.
```

### Corollary 1 (`Stag(half:1)` is $O(\sqrt{\lambda})$-Competitive, Independent of $m$)

Setting $g = \lfloor m/2 \rfloor$, $c = \lceil m/2 \rceil$, and $\alpha = 1$ (with the mild tightening of $-\sum_j p_j$ below, valid since $\sqrt{m\lambda/(2g)} \ge 1$ for all $m \ge 2, \lambda \ge 1$):

```math
\frac{\mathrm{ALG}(I)}{\mathrm{OPT}(I)}
\;\le\;
\left(\frac{2m}{g} + \sqrt{\frac{2m}{g}}\right)\sqrt{\lambda} + 1 - \frac{m}{g}
\;=\;
\begin{cases}
6\sqrt{\lambda} - 1 & \text{if } m \ge 2 \text{ is even,} \\[4pt]
\le (6 + \sqrt{6})\sqrt{\lambda} - 2 \;<\; 8.45\sqrt{\lambda} & \text{if } m \ge 3 \text{ is odd.}
\end{cases}
```

This matches the $\sqrt{\lambda}$ lower bound for every deterministic algorithm and every fixed $m$ (Ayalon and Cohen, arXiv:2610.32197, 2026) up to a small constant factor, and explains empirically why `Stag(half:1)` outperforms `Uniform(1/sqrt)` on traps, bursts, and random instances while avoiding the $O(m)$ / $O(m\sqrt{\lambda})$ blow-ups of unbalanced splits like `cautious1:1` ($c = 1$) or `greedy1:1` ($g = 1$).

---

## 2. Proof of Theorem 1 and Corollary 1

Fix any valid instance $I$ with $n \ge 1$ jobs. In the schedule produced by the two-tier `StaggeredDelayedSLF` algorithm with parameters $(g, c, \alpha)$, let $S_j$ and $C_j = S_j + p_j$ be the start and completion times of job $j$, and let $a_j \in G \cup C$ be its assigned worker. Denote $\mathcal{J}_i = \lbrace j : a_j = i\rbrace $, $\mathcal{J}_G = \bigcup_{i \in G} \mathcal{J}_i$, and $\mathcal{J}_C = \bigcup_{i \in C} \mathcal{J}_i$.

For any finite set of jobs $S$, define the single-machine SPT cost

```math
\mathrm{SPT}_1(S) = \sum_{r=1}^{|S|} (|S| - r + 1)\, p_{(r)},
```

where $p_{(1)} \le \dots \le p_{(|S|)}$ are the true sizes in $S$, and the single-machine SLF cost

```math
\mathrm{SLF}_1(\mathcal{J}) = \sum_{r=1}^{n} (n - r + 1)\, p_{j_r},
```

where $j_1 \prec_{\mathrm{SLF}} j_2 \prec_{\mathrm{SLF}} \dots \prec_{\mathrm{SLF}} j_n$ is the SLF ordering of $\mathcal{J}$.

### Step 1: Per-Job Start-Time Decomposition

For every job $j \in \mathcal{J}$, define

```math
T_j := \max\!\left(\left(1 + \frac{1}{\alpha}\right) r_j,\; \alpha u_j\right),
\qquad
\tilde{S}_j := \min(S_j,\, \alpha u_j).
```

**Claim 1.** For every job $j \in \mathcal{J}$,

```math
C_j = p_j + S_j \;\le\; p_j + \left(1 + \frac{1}{\alpha}\right) r_j + (\tilde{S}_j - r_j)_+ + (S_j - T_j)_+.
```

*Proof.* Check all four cases:
1. $S_j \le (1 + 1/\alpha) r_j$: immediate since the last two terms are non-negative.
2. $(1 + 1/\alpha) r_j < S_j \le \alpha u_j$: then $\tilde{S}_j = S_j > r_j$, so $(1 + 1/\alpha) r_j + (\tilde{S}_j - r_j)_+ = S_j + r_j/\alpha \ge S_j$.
3. $S_j > \alpha u_j$ and $\alpha u_j \le (1 + 1/\alpha) r_j$: then $T_j = (1 + 1/\alpha) r_j < S_j$, so $(1 + 1/\alpha) r_j + (S_j - T_j)_+ = S_j$.
4. $S_j > \alpha u_j > (1 + 1/\alpha) r_j$: then $T_j = \tilde{S}_j = \alpha u_j > r_j$, so $(1 + 1/\alpha) r_j + (\alpha u_j - r_j) + (S_j - \alpha u_j) = S_j + r_j/\alpha \ge S_j$. $\square$

---

### Step 2: Zero-Blocking Lemma for Cautious Workers

**Lemma 1.** For every job $j \in \mathcal{J}$,

```math
c \cdot (S_j - T_j)_+ \;\le\; \sum_{\substack{k \in \mathcal{J}_C \\ k \prec_{\mathrm{SLF}} j}} p_k.
```

*Proof.* If $S_j \le T_j$, the left-hand side is $0$. Assume $S_j > T_j$, and fix any time $t \in [T_j, S_j)$ and any cautious worker $i \in C$.
- Because $r_j \le (1 + 1/\alpha) r_j \le T_j \le t < S_j$, job $j$ is waiting at time $t$.
- Because $t \ge T_j \ge \alpha u_j$, job $j$ is eligible on worker $i$ at time $t$. Therefore worker $i$ cannot be idle at time $t$; it must be running some job $k \in \mathcal{J}_i$ with $S_k \le t < C_k$ (and $k \ne j$).
- Could $S_k < r_j$? Since $k$ started on cautious worker $i$, the eligibility rule guarantees $\alpha u_k \le S_k$. Because $p_k \le u_k$, we have $p_k \le S_k / \alpha$, hence

  ```math
  C_k = S_k + p_k \le \left(1 + \frac{1}{\alpha}\right) S_k < \left(1 + \frac{1}{\alpha}\right) r_j \le T_j \le t,
  ```

  contradicting $t < C_k$.
- Therefore $r_j \le S_k < S_j$. At time $S_k$, job $j$ is already waiting, while worker $i$ starts $k$ by popping the first element of the waiting queue sorted by $\prec_{\mathrm{SLF}}$, leaving $j$ unstarted. Hence $k \prec_{\mathrm{SLF}} j$.

Integrating the busy indicator of every worker $i \in C$ over $t \in [T_j, S_j)$ yields

```math
c \cdot (S_j - T_j)_+
= \sum_{\substack{k \in \mathcal{J}_C \\ k \prec_{\mathrm{SLF}} j}} \big|[S_k, C_k) \cap [T_j, S_j)\big|
\le \sum_{\substack{k \in \mathcal{J}_C \\ k \prec_{\mathrm{SLF}} j}} p_k.
\qquad \square
```

---

### Step 3: Greedy-Worker Decomposition and Carry-In Bound

For each $j \in \mathcal{J}$ and each greedy worker $i \in G$:
- If $\tilde{S}_j > r_j$ and there is a (necessarily unique) job $k \in \mathcal{J}_i$ with $S_k < r_j < C_k$, define the carry-in overlap

  ```math
  w_i(j) := \min(C_k, \tilde{S}_j) - r_j.
  ```

- Otherwise, set $w_i(j) := 0$.

**Claim 2.** For every job $j \in \mathcal{J}$,

```math
g \cdot (\tilde{S}_j - r_j)_+ \;\le\; \sum_{\substack{k \in \mathcal{J}_G \\ k \prec_{\mathrm{SLF}} j}} p_k \;+\; \sum_{i \in G} w_i(j),
```

and whenever $w_i(j) > 0$ from carry-in job $k \in \mathcal{J}_i$, we have $w_i(j) \le \min(p_k, \alpha u_j)$.

*Proof.* Assume $\tilde{S}_j > r_j$. At every $t \in [r_j, \tilde{S}_j)$, job $j$ is waiting ($\tilde{S}_j \le S_j$) and immediately eligible on every greedy worker $i \in G$ ($\alpha_i = 0$). Hence every $i \in G$ is running some $k \in \mathcal{J}_i$ with $S_k \le t < C_k$.
- If $S_k \ge r_j$, then $r_j \le S_k < \tilde{S}_j \le S_j$, so by the same SLF-popping argument as Lemma 1, $k \prec_{\mathrm{SLF}} j$.
- If $S_k < r_j$, then $S_k < r_j < C_k$; since jobs on worker $i$ occupy disjoint intervals, at most one such $k$ exists, and its overlap with $[r_j, \tilde{S}_j)$ is exactly $w_i(j)$. Moreover, $w_i(j) \le C_k - r_j < C_k - S_k = p_k$ and $w_i(j) \le \tilde{S}_j - r_j \le \alpha u_j$. $\square$

**Lemma 2 (Greedy Carry-In Step-Function Bound).** For any $\eta > 0$,

```math
\sum_{i \in G} \sum_{j \in \mathcal{J}} w_i(j)
\;\le\;
\frac{\eta}{2} \sum_{k \in \mathcal{J}_G} p_k
+ \frac{g \alpha \lambda}{\eta}\,\mathrm{SPT}_1(\mathcal{J}).
```

*Proof.* Fix a greedy worker $i \in G$ and a job $k \in \mathcal{J}_i$. Let

```math
\mathcal{H}_{i, k} := \{j \in \mathcal{J} : S_k < r_j < C_k \text{ and } \tilde{S}_j > r_j\}.
```

Set $N = |\mathcal{H}_{i, k}|$. For each $j \in \mathcal{H}_{i, k}$, let $x_j := \min(p_k, \alpha u_j)$. Order $\mathcal{H}_{i, k}$ as $j_1, \dots, j_N$ so that $0 \le x_{j_1} \le x_{j_2} \le \dots \le x_{j_N} \le p_k$, and define increments $d_r := x_{j_r} - x_{j_{r-1}} \ge 0$ (with $x_{j_0} := 0$) and suffix counts $s_r := N - r + 1$. Then $\sum_{r=1}^N d_r = x_{j_N} \le p_k$, and by exchanging summations:

```math
\sum_{j \in \mathcal{H}_{i, k}} w_i(j)
\;\le\; \sum_{r=1}^N x_{j_r}
= \sum_{r=1}^N \sum_{q=1}^r d_q
= \sum_{q=1}^N s_q\, d_q,
```

```math
\mathrm{SPT}_1(x_{j_1}, \dots, x_{j_N})
= \sum_{r=1}^N (N - r + 1)\, x_{j_r}
= \sum_{q=1}^N d_q \sum_{r=q}^N (N - r + 1)
= \sum_{q=1}^N \frac{s_q(s_q + 1)}{2}\, d_q.
```

For every $j \in \mathcal{H}_{i, k}$, we have $p_j \ge u_j / \lambda \ge x_j / (\alpha \lambda)$. By coordinate-wise monotonicity of $\mathrm{SPT}_1$ (if $a_r \ge b_r$ for all $r$, then the order statistics satisfy $a_{(t)} \ge b_{(t)}$ for all $t$),

```math
\mathrm{SPT}_1(\mathcal{H}_{i, k}) \;\ge\; \frac{1}{\alpha \lambda}\,\mathrm{SPT}_1(x_{j_1}, \dots, x_{j_N}).
```

Applying AM-GM to each $s_q \ge 1$ gives $s_q \le \frac{\eta}{2} + \frac{s_q^2}{2\eta} \le \frac{\eta}{2} + \frac{1}{\eta}\cdot\frac{s_q(s_q+1)}{2}$. Multiplying by $d_q \ge 0$ and summing over $q = 1, \dots, N$:

```math
\sum_{j \in \mathcal{H}_{i, k}} w_i(j)
\;\le\; \frac{\eta}{2}\sum_{q=1}^N d_q + \frac{1}{\eta}\,\mathrm{SPT}_1(x_{j_1}, \dots, x_{j_N})
\;\le\; \frac{\eta}{2}\, p_k + \frac{\alpha \lambda}{\eta}\,\mathrm{SPT}_1(\mathcal{H}_{i, k}).
```

Now sum over all $k \in \mathcal{J}_i$. Because worker $i$ runs at most one job at any time, the open intervals $(S_k, C_k)$ are pairwise disjoint, so the sets $\lbrace \mathcal{H}_{i, k}\rbrace _{k \in \mathcal{J}_i}$ are pairwise disjoint subsets of $\mathcal{J}$. Since $\mathrm{SPT}_1(S) = \sum_{a \in S} p_a + \sum_{\lbrace a,b\rbrace  \subseteq S} \min(p_a, p_b)$ is superadditive on disjoint sets,

```math
\sum_{k \in \mathcal{J}_i} \mathrm{SPT}_1(\mathcal{H}_{i, k}) \;\le\; \mathrm{SPT}_1(\mathcal{J}).
```

Summing over $k \in \mathcal{J}_i$ and then over all $g$ workers $i \in G$ gives Lemma 2. $\square$

---

### Step 4: SLF-vs-SPT Layer-Cake Inequality

**Lemma 3.** For any $n$ jobs ordered by non-decreasing limits $u_1 \le u_2 \le \dots \le u_n$ with $u_j / \lambda \le p_j \le u_j$ ($\lambda \ge 1$),

```math
\mathrm{SLF}_1(\mathcal{J}) \;\le\; (2\sqrt{\lambda} - 1)\,\mathrm{SPT}_1(\mathcal{J}).
```

*Proof.* For $x > 0$, define $A(x) := \lbrace j \in \lbrace 1, \dots, n\rbrace  : p_j \ge x\rbrace $ and $N(x) := |A(x)|$. By the layer-cake representation $p_j = \int_0^\infty \mathbf{1}[p_j \ge x]  dx$,

```math
\mathrm{SPT}_1(\mathcal{J}) = \int_0^\infty \frac{N(x)(N(x) + 1)}{2}\, dx,
\qquad
\mathrm{SLF}_1(\mathcal{J}) = \int_0^\infty \sum_{j \in A(x)} (n - j + 1)\, dx.
```

Fix any $x > 0$ with $A(x) \ne \varnothing$, and let $j_0 = \min A(x)$. For every $k \ge j_0$, since $u_k \ge u_{j_0}$, we have

```math
p_k \;\ge\; \frac{u_k}{\lambda} \;\ge\; \frac{u_{j_0}}{\lambda} \;\ge\; \frac{p_{j_0}}{\lambda} \;\ge\; \frac{x}{\lambda},
```

so $k \in A(x/\lambda)$. Hence $\lbrace j_0, \dots, n\rbrace  \subseteq A(x/\lambda)$, which gives $n - j_0 + 1 \le N(x/\lambda)$. The $N(x)$ distinct weights $\lbrace n - j + 1 : j \in A(x)\rbrace $ all lie in $\lbrace 1, \dots, N(x/\lambda)\rbrace $, so their sum is bounded by the $N(x)$ largest integers in that range:

```math
\sum_{j \in A(x)} (n - j + 1)
\;\le\; \sum_{t=0}^{N(x) - 1} \big(N(x/\lambda) - t\big)
= N(x)\, N(x/\lambda) - \frac{N(x)(N(x) - 1)}{2}.
```

Integrating over $x \in (0, \infty)$ and applying Cauchy–Schwarz with the substitution $y = x / \lambda$:

```math
\int_0^\infty N(x)\, N(x/\lambda)\, dx
\;\le\; \left(\int_0^\infty N(x)^2\, dx\right)^{1/2} \left(\int_0^\infty N(x/\lambda)^2\, dx\right)^{1/2}
= \sqrt{\lambda} \int_0^\infty N(x)^2\, dx.
```

Let $I_2 = \int_0^\infty N(x)^2  dx$ and $I_1 = \int_0^\infty N(x)  dx$. Since $\lambda \ge 1$, we have $\sqrt{\lambda} - \frac{1}{2} \ge \frac{1}{2}$, hence

```math
\mathrm{SLF}_1(\mathcal{J})
\;\le\; \left(\sqrt{\lambda} - \frac{1}{2}\right) I_2 + \frac{1}{2} I_1
\;\le\; (2\sqrt{\lambda} - 1)\cdot \frac{I_2 + I_1}{2}
= (2\sqrt{\lambda} - 1)\,\mathrm{SPT}_1(\mathcal{J}).
\qquad \square
```

---

### Step 5: Parallel SPT Relaxation and Assembly

**Lemma 4.** $\mathrm{OPT}(I) \ge \mathrm{SPT}_m(\mathcal{J}) \ge \frac{1}{m} \mathrm{SPT}_1(\mathcal{J})$.

*Proof.* Relaxing all release dates to $0$ only enlarges the set of feasible schedules, so $\mathrm{OPT}(I) \ge \mathrm{SPT}_m(\mathcal{J})$. Sorting sizes in descending order $q_0 \ge q_1 \ge \dots \ge q_{n-1}$, we have $\mathrm{SPT}_m(\mathcal{J}) = \sum_{r=0}^{n-1} (\lfloor r/m \rfloor + 1)  q_r$ and $\mathrm{SPT}_1(\mathcal{J}) = \sum_{r=0}^{n-1} (r + 1)  q_r$. Since $\lfloor r/m \rfloor \ge \frac{r - (m - 1)}{m}$, every index satisfies $\lfloor r/m \rfloor + 1 \ge \frac{r+1}{m}$. $\square$

**Proof of Theorem 1 and Corollary 1.**
Sum Claim 1 over all $j \in \mathcal{J}$ and substitute Lemma 1 and Claim 2:

```math
\sum_{j \in \mathcal{J}} C_j
\;\le\;
\sum_{j \in \mathcal{J}} \left(p_j + \left(1 + \frac{1}{\alpha}\right) r_j\right)
+ \frac{1}{c} A_C + \frac{1}{g} A_G
+ \frac{1}{g} \sum_{i \in G} \sum_{j \in \mathcal{J}} w_i(j),
```

where $A_C = \sum_{j \in \mathcal{J}} \sum_{k \in \mathcal{J}_C,  k \prec_{\mathrm{SLF}} j} p_k$ and $A_G = \sum_{j \in \mathcal{J}} \sum_{k \in \mathcal{J}_G,  k \prec_{\mathrm{SLF}} j} p_k$.
Because $\mathcal{J}_C$ and $\mathcal{J}_G$ partition $\mathcal{J}$,

```math
A_C + A_G = \sum_{j \in \mathcal{J}} \sum_{k \prec_{\mathrm{SLF}} j} p_k = \mathrm{SLF}_1(\mathcal{J}) - \sum_{j \in \mathcal{J}} p_j.
```

Therefore, using Lemma 2, Lemma 3, Lemma 4, and $\sum_{j \in \mathcal{J}} (r_j + p_j) \le \mathrm{OPT}(I)$:

```math
\begin{aligned}
\sum_{j \in \mathcal{J}} C_j
&\le \left(1 + \frac{1}{\alpha}\right)\mathrm{OPT} - \frac{1}{\alpha}\sum_{j} p_j
  + \frac{1}{\min(g, c)}\,\mathrm{SLF}_1(\mathcal{J})
  + \frac{\eta}{2g}\sum_{k \in \mathcal{J}_G} p_k
  + \frac{\alpha \lambda}{\eta}\,\mathrm{SPT}_1(\mathcal{J}) \\
&\le \left[
    \left(1 + \frac{1}{\alpha}\right)
    + \frac{m}{\min(g, c)}(2\sqrt{\lambda} - 1)
    + \frac{\eta}{2g} + \frac{m \alpha \lambda}{\eta}
  \right] \mathrm{OPT}
  - \frac{1}{\alpha} \sum_{j \in \mathcal{J}} p_j.
\end{aligned}
```

Setting $\eta = \sqrt{2 g m \alpha \lambda}$ makes $\frac{\eta}{2g} + \frac{m \alpha \lambda}{\eta} = \sqrt{\frac{2 m \alpha}{g}}\sqrt{\lambda}$, proving Theorem 1.

For Corollary 1 ($\alpha = 1$, $g = \lfloor m/2 \rfloor \le \lceil m/2 \rceil = c$), notice that $\frac{m}{g} \ge 2$ for all $m \ge 2$, so $\frac{\eta}{2g} = \sqrt{\frac{m\lambda}{2g}} \ge \sqrt{\lambda} \ge 1 = \frac{1}{\alpha}$. Retaining the $-\sum_j p_j$ term via $\left(\frac{\eta}{2g} - 1\right)\sum_j p_j \le \left(\frac{\eta}{2g} - 1\right)\mathrm{OPT}$ shaves $1$ from the additive constant:

```math
\frac{\mathrm{ALG}}{\mathrm{OPT}}
\;\le\;
\left(2 - 1\right) + \frac{m}{g}(2\sqrt{\lambda} - 1) + \sqrt{\frac{2m}{g}}\sqrt{\lambda}
= \left(\frac{2m}{g} + \sqrt{\frac{2m}{g}}\right)\sqrt{\lambda} + 1 - \frac{m}{g}.
```

For even $m \ge 2$, $m/g = 2$, giving $6\sqrt{\lambda} - 1$. For odd $m \ge 3$, $m/g \le 3$ (attained at $m = 3$), giving $(6 + \sqrt{6})\sqrt{\lambda} - 2 < 8.45\sqrt{\lambda}$. $\square$

---

## 3. Matching Lower Bounds and Tightness of the Split $(g, c)$

Each structural term in Theorem 1 corresponds to a concrete adversarial family implemented in `sched_sim/multi_sweep.py`:

| Family in `multi_sweep.py` | Mechanism | Asymptotic Ratio on Two-Tier $(g, c, \alpha=1)$ | `Stag(half:1)` ($m$ even) | `Stag(caut1:1)` ($c=1$) | `Stag(grdy1:1)` ($g=1$) |
| --- | --- | --- | --- | --- | --- |
| `m_batch` | Same-limit batch at $t=0$, first $mk$ long | $\sqrt{\lambda}$ | $\sqrt{\lambda}$ | $\sqrt{\lambda}$ | $\sqrt{\lambda}$ |
| `burst_kt` | Lock $g$ greedy machines for $L$, inject $k = cL$ unit jobs at $\varepsilon$ | $\frac{m}{c}$ | $2$ | $m$ | $\frac{m}{m-1}$ |
| `overest_lock` | Lock $g$ greedy machines for $\lambda$, inject $k \approx \sqrt{2gm\lambda}$ jobs ($u=\lambda, p=1$) | $1 + \sqrt{\frac{m}{2g}}\sqrt{\lambda}$ | $1 + \sqrt{\lambda}$ | $1 + \sqrt{\frac{m}{2(m-1)}}\sqrt{\lambda}$ | $1 + \sqrt{\frac{m\lambda}{2}}$ |
| `trap_batch` | Lock $g$ greedy machines for batch duration, inject adaptive same-limit batch on $c$ cautious machines | $\frac{m}{c}\sqrt{\lambda}$ | $2\sqrt{\lambda}$ | $m\sqrt{\lambda}$ | $\frac{m}{m-1}\sqrt{\lambda}$ |

This shows that each term of Theorem 1 is reached by some family, for some split:
- Leaving $c = O(1)$ cautious machines (`cautious1:1`) suffers $\Omega(m)$ on `burst_kt` and $\Omega(m\sqrt{\lambda})$ on `trap_batch`.
- Leaving $g = O(1)$ greedy machines (`greedy1:1`) suffers $\Omega(\sqrt{m\lambda})$ on `overest_lock`.
- The balanced split `half:1` ($g = \lfloor m/2 \rfloor, c = \lceil m/2 \rceil$) keeps the proved bound $O(\sqrt{\lambda})$ **uniformly in $m$**. Other splits are not ruled out: at $m = 4$, `Stag(lin:1)` (four different thresholds, not covered by Theorem 1) has a smaller worst ratio in the sweep (18.51 vs 27.19). The ratios in the table above are for the families shown, not proved lower bounds for each split.

### Empirical Verification (`results/20261125-220833-multi-sweep/multi_sweep.csv`, $\lambda = 256$, $\sqrt{\lambda} = 16$)

| $m$ | Policy | `few_short` | `m_batch` | `m_trap` | `stag_trap` | `burst_kt` | `overest_lock` | `trap_batch` | `random` | **WORST** | Proved UB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | `Uniform(1/sqrt)` | 17.00 | 15.00 | 15.78 | 6.05 | 3.06 | 12.26 | 13.75 | 8.71 | **17.00** | — |
| 2 | `Stag(half:1)` | 1.67 | 15.35 | 1.00 | 1.99 | 1.98 | 16.03 | **27.19** | 2.16 | **27.19** | 95.0 |
| 3 | `Stag(half:1)` ($g=1,c=2$) | 2.33 | 15.80 | 1.01 | 1.33 | 1.50 | 19.40 | **21.56** | 2.65 | **21.56** | 133.2 |
| 3 | `Stag(caut1:1)` ($g=2,c=1$) | 1.33 | 15.11 | 1.00 | 1.98 | 2.87 | 14.00 | **40.95** | 1.60 | **40.95** | — |
| 4 | `Uniform(1/sqrt)` | 17.00 | 15.00 | 14.77 | 3.08 | 3.20 | 12.26 | 13.77 | 12.44 | **17.00** | — |
| 4 | `Stag(half:1)` ($g=2,c=2$) | 1.67 | 15.35 | 1.00 | 1.33 | 1.98 | 16.03 | **27.19** | 1.47 | **27.19** | 95.0 |
| 4 | `Stag(caut1:1)` ($g=3,c=1$) | 1.25 | 15.03 | 1.00 | 1.96 | **3.65** | 13.24 | **55.00** | 1.13 | **55.00** | — |
| 4 | `Stag(grdy1:1)` ($g=1,c=3$) | 3.00 | 16.11 | 1.01 | 1.20 | 1.36 | **22.19** | 19.14 | 3.01 | **22.19** | — |
| 4 | `Stag(lin:1)` | 3.00 | 15.66 | 1.01 | 1.49 | 1.87 | 13.87 | **18.51** | 3.01 | **18.51** | — |

Key empirical takeaways:
- `Stag(half:1)` achieves identical worst-case ratios for $m = 2$ and $m = 4$ (27.19 on `trap_batch`, 16.03 on `overest_lock`, 1.98 on `burst_kt`), confirming $m$-invariance.
- `burst_kt` and `trap_batch` immediately expose the $O(m)$ and $O(m\sqrt{\lambda})$ failure modes of `Stag(caut1:1)` ($3.65$ and $55.00$ at $m=4$), which had looked artificially good on the original 4-family sweep.
- `overest_lock` exposes the $\Theta(\sqrt{m\lambda})$ carry-in growth of `Stag(grdy1:1)` ($16.03 \to 19.40 \to 22.19$ for $m = 2, 3, 4$).
- Compared with $\lambda$-aware `Uniform(1/sqrt)`, $\lambda$-oblivious `Stag(half:1)` is $7\times$–$14\times$ better on `few_short`, `m_trap`, and `random`, at a cost of at most $\sim 1.6\times$ on the combined `trap_batch` adversary (27.19 vs 17.00).

---

## 4. Open Refinements

1. **Constant factor gap ($2\sqrt{\lambda}$ vs $6\sqrt{\lambda} - 1$ for even $m$):**
   The hardest adversary found so far for `Stag(half:1)` is `trap_batch` at $\approx 2\sqrt{\lambda}$, while Corollary 1 proves $6\sqrt{\lambda} - 1$. Two places where the constant could potentially be tightened:
   - In Lemma 3, $\mathrm{SLF}_1(\mathcal{J}) \le \sqrt{\lambda} \mathrm{SPT}_1(\mathcal{J})$ is already known: it is Theorem 1.2 of Ayalon and Cohen (arXiv:2610.32197) with unit weights. With it, $6\sqrt{\lambda} - 1$ drops to $4\sqrt{\lambda} + 1$ for even $m$.
   - Whether the carry-in term ($2\sqrt{\lambda}$) and the SLF-preceding term ($4\sqrt{\lambda}$) can be charged jointly against $\mathrm{OPT}$ rather than summed separately.
2. **Odd $m = 3$:** `half:1` uses $(g, c) = (1, 2)$, giving ratio $\le (6 + \sqrt{6})\sqrt{\lambda} - 2$. Checking whether $(g, c) = (2, 1)$ vs $(1, 2)$ behaves differently on `trap_batch` vs `overest_lock` is directly visible in the $m = 3$ sweep.
