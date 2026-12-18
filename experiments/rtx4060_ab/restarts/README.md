# Does a limit of eight sequences improve throughput across fresh launches?

**No reliable improvement on this setup.** With eight clients, setting
`--max-num-seqs 8` gave a geometric mean throughput ratio of **0.9846**
relative to the default. Across eight pairs of fresh server launches
the exact two-sided randomization p-value was **48/70 = 0.686**.
The conservative 95% interval **[0.9103, 1.0406]** spans both a slowdown
and a speedup. This experiment cannot establish equivalence.

The [first two comparisons](../README.md) in
[Lamport #204](https://github.com/inferphysics/lamport/pull/204) went in
opposite directions. In each, the server that ran second was faster.
Those observations prompted this follow-up. They are excluded from the
eight new pairs, and the submitted score is unchanged.
The [protocol and analysis](https://github.com/a88132100/lamport/tree/156908e550d826cde826683b87756d2fdc918895/experiments/rtx4060_ab)
were published before this collection began.

## Every launch pair

A is the engine default under the [original operating constraints](../WINDOWS.md).
B is the plan. Both run Qwen3-0.6B-Base in BF16 on one desktop RTX 4060
with the Windows build of vLLM 0.34.0+cu132. The sequence limit is the only
difference. The closed loop already limits demand to eight clients.

| Pair | Start (UTC) | Order | A output tok/s | B output tok/s | B/A |
|---:|---|:---:|---:|---:|---:|
| [1](pair-01.json) | 03:31 | BA | 320.1448 | 319.1180 | 0.996793 |
| [2](pair-02.json) | 03:36 | BA | 300.3878 | 300.6534 | 1.000884 |
| [3](pair-03.json) | 03:41 | AB | 299.0968 | 248.6435 | 0.831315 |
| [4](pair-04.json) | 03:46 | BA | 301.6258 | 305.2985 | 1.012177 |
| [5](pair-05.json) | 04:23 | AB | 257.7095 | 273.1849 | 1.060050 |
| [6](pair-06.json) | 04:28 | BA | 270.0258 | 275.8233 | 1.021470 |
| [7](pair-07.json) | 04:32 | AB | 260.2979 | 254.2590 | 0.976800 |
| [8](pair-08.json) | 05:50 | AB | 278.8867 | 277.3476 | 0.994481 |

The files retain the two launch slots. In a **BA** file, `baseline` contains
B and `plan` contains A. This table always puts the default in column A.
Use the unrounded rates in the files to reproduce the ratios.

- B was faster in four of eight pairs. Pair 3 had the largest difference
  (B/A = 0.8313). It remains in the analysis. Across all four AB pairs,
  B/A was 0.9619. Across the four BA pairs, B/A was 1.0078.
- The second server was faster in two of eight pairs. Its geometric mean
  ratio to the first was 0.9770. The apparent second-launch advantage in
  the original two pairs did not persist. There is no evidence here
  identifying a cause for the variation.
- All 16 new servers completed on 18 December 2026. Each received 8 warm-ups
  and 256 measured requests with 192 input and 64 output tokens. All 4,096
  measured requests produced their full output, for 262,144 tokens.
  No started pair failed, was dropped or was replaced.

## Interruptions and interpretation

Before each pair we checked available resources and the local port. The
largest gaps were after pair 4 (03:50 to 04:23 UTC, host load) and pair 7
(04:37 to 05:50 UTC, GPU activity and host headroom). Gaps were between
pairs. We kept the assigned orders throughout. Normal desktop activity,
changing clock speeds, heat and caches can affect throughput. There was
no attempt to attribute a particular observation to any of them.

The unit for inference is a **pair**. Each arm contributes its aggregate
output tokens per second. The [analysis](../restarts.py) averages the
eight log B/A ratios and enumerates all 70 balanced order assignments for
a two-sided test. The interval inverts this test assuming a common
multiplicative effect. The inference assumes that one launch does not
change the next launch's potential outcomes. Residual carryover would
weaken that interpretation. See the [frozen derivation](PROTOCOL.md).
A within-run bootstrap alone does not measure this restart variability.

## Reproduce offline

Use the [development setup](../README.md#recheck-in-a-lamport-development-environment)
at the commit containing this report. From the repository root run

```sh
python experiments/rtx4060_ab/restarts.py
python -m pytest -q experiments/rtx4060_ab
```

The script checks pair membership, launch settings, measurements and each
stored comparison before printing all eight ratios and the estimates.
To collect new observations, use the [launch instructions](../WINDOWS.md#primary-pair-then-the-reverse-pair)
with the [order and stopping rules](PROTOCOL.md), saving each pair to
a separate directory from this record.

OpenAI Codex ran this follow-up and wrote the report for @a88132100.
