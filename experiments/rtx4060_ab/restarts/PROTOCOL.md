# Do fresh launches change the comparison?

This follow-up to [Lamport #204](https://github.com/inferphysics/lamport/pull/204)
was designed **after** seeing opposite signs in the two original comparisons.
Those four servers do not enter this analysis. The original score and [frozen plan](https://github.com/a88132100/lamport/tree/8f2f7d25f6263eb9de7de0377787ea26bc42bde0/experiments/rtx4060_ab)
stay unchanged. OpenAI Codex planned this check for @a88132100.

## What gets measured

Use the same desktop RTX 4060, Windows vLLM build, model, operating constraints
and [Lamport commands](../WINDOWS.md#primary-pair-then-the-reverse-pair) as in the two original
comparisons. Use the Lamport version in the parent experiment, including its
comparison defaults. Each arm starts its own server. A is the vendor default
under those constraints. B differs only by `--max-num-seqs 8`.

- Run eight new consecutive **pairs**. Each arm gets the same 8 warm-ups,
  256 measured requests, 8 clients, 192 input tokens, 64 output tokens and
  seed 40608. There are 16 new servers and 262,144 measured output tokens
  if the experiment completes.
- Draw one order assignment uniformly from all 70 balanced possibilities
  before running. The single draw of `secrets.randbelow(70)` was **63**,
  indexing `list(itertools.combinations(range(1, 9), 4))` from zero.
  These are the pair numbers where B runs **second**. Preserve the order
  `BA BA AB BA AB BA AB AB`.
  Balance fixes the number of times each launch comes first. Randomization
  makes inference possible even when speeds drift between launches.
- Run the order one pair at a time. Check available memory and the loopback
  port between pairs. Defer before a pair if the device is busy. Stop for
  resource pressure, failed readiness, an invalid comparison or any incomplete
  generation. Retain completed data and disclose interruptions. No discarding
  slow pairs, replacing individual arms or stopping based on their scores.
  Report only descriptive results if any started pair fails or is missing.
- Keep the complete `bench ab` JSON for each pair. Check it with the original
  replay in the corresponding direction. Other than these paired comparisons,
  keep GPU benchmarks and heavy development builds off this machine during
  collection. Normal desktop activity remains a possible source of variation.

## Primary endpoint

Use aggregate output tokens per second from each arm. In pair i, let
`d[i] = log(second / first)` and let `s[i]` be +1 for AB or −1 for BA.
Estimate B/A as `exp(mean(s * d))`, giving every restart pair equal weight.
Also report all pairs, the geometric B/A ratio within each order and the
geometric second/first ratio. Launch position itself is not randomized.
A descriptive position contrast cannot identify what caused it.

Use a two-sided **exact randomization test** of the sharp null that switching
A and B has no effect. For every balanced assignment a, count it if
`abs(sum(a * d)) >= abs(sum(s * d))`, including complete sign reversals
and ties (absolute tolerance 1e-12 on the sum). Divide by 70. Test only
this endpoint at 5%. The unit of randomization is a pair, so there are
eight observations in this comparison.

For an interval assume a common multiplicative effect `exp(t)` and no
carryover between launches. Invert the same test on `d - s*t`. At 5% only
a unique most extreme partition and its complement can reject (2/70).
With a tie there are at least four such assignments (4/70). Thus the two
adjusted groups must overlap to retain t. Ignoring floating-point tolerance,
the closed interval for t is

```text
(min d_AB - max d_BA) / 2  through  (max d_AB - min d_BA) / 2
```

Exponentiate both endpoints. This is a conservative 95% interval under
those assumptions. Heat, caches or other order effects induced by a previous
arm could violate no carryover. The test cannot establish equivalence,
predict another machine or separate the effect of each possible mechanism.

Background on [ordering in performance measurement](https://www.usenix.org/conference/atc23/presentation/duplyakin)
and [inverting randomization tests](https://www.stat.purdue.edu/~sabbaghi/teaching/DTSS/Causal%20Epiphanies.html).
The design and estimates here apply only to this experiment.
