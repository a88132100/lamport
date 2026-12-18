"""Paired server restarts for the single-device vLLM comparison. See restarts/PROTOCOL.md."""

from __future__ import annotations

import hashlib
import json
import math
from itertools import combinations
from pathlib import Path
from statistics import fmean

from lamport import serve
from replay import replay

HERE = Path(__file__).resolve().parent
N = 8
ASSIGNMENTS = tuple(
    tuple(1 if i in ab else -1 for i in range(1, N + 1))
    for ab in combinations(range(1, N + 1), N // 2)
)
ORDER = ASSIGNMENTS[63]


def p_value(d: list[float], s: tuple[int, ...], shift: float = 0.0) -> float:
    """Sharp-null p-value for a constant shift in log throughput when switching A to B."""
    if s not in ASSIGNMENTS or len(d) != N or not all(map(math.isfinite, d)):
        raise ValueError("Expected eight finite contrasts and four pairs per order")
    adjusted = [x - sign * shift for x, sign in zip(d, s, strict=True)]

    def score(a: tuple[int, ...]) -> float:
        return abs(math.fsum(sign * x for sign, x in zip(a, adjusted, strict=True)))

    threshold = score(s) - 1e-12
    return sum(score(a) >= threshold for a in ASSIGNMENTS) / len(ASSIGNMENTS)


def estimates(d: list[float], s: tuple[int, ...] = ORDER) -> dict[str, float]:
    p = p_value(d, s)
    ab = [x for x, sign in zip(d, s, strict=True) if sign == 1]
    ba = [x for x, sign in zip(d, s, strict=True) if sign == -1]
    return {
        "B/A": math.exp((fmean(ab) - fmean(ba)) / 2),
        "lower": math.exp((min(ab) - max(ba)) / 2),
        "upper": math.exp((max(ab) - min(ba)) / 2),
        "p": p,
        "B/A when B second": math.exp(fmean(ab)),
        "B/A when B first": math.exp(-fmean(ba)),
        "second/first": math.exp(fmean(d)),
    }


def rates(path: Path, sign: int) -> tuple[float, float, str]:
    run = json.loads(path.read_bytes())
    launch = serve.load(HERE / "plan.vllm.json")
    replay(run, launch, reverse=sign < 0)
    arms = [run["baseline"], run["plan"]]
    a, b = (arm["summary"]["output_tok_s"] for arm in arms)
    if not all(math.isfinite(v) and v > 0 for v in (a, b)):
        raise ValueError("Invalid throughput")
    records = [arm["records"] for arm in arms]
    digest = hashlib.sha256(json.dumps(records, sort_keys=True, allow_nan=False).encode())
    return a, b, digest.hexdigest()


def analyse(root: Path) -> dict[str, float]:
    files = [root / f"pair-{i:02}.json" for i in range(1, N + 1)]
    if sorted(root.glob("pair-*.json")) != files:
        raise ValueError("Expected exactly the eight preassigned pairs")
    seen: set[str] = set()
    d: list[float] = []
    print("pair order first_tok/s second_tok/s B/A")
    for i, (path, sign) in enumerate(zip(files, ORDER, strict=True), start=1):
        first, second, digest = rates(path, sign)
        if digest in seen:
            raise ValueError(f"Duplicate measurements at pair {i}")
        seen.add(digest)
        delta = math.log(second / first)
        d.append(delta)
        order = "AB" if sign == 1 else "BA"
        print(f"{i:>4} {order:>5} {first:>11.4f} {second:>12.4f} {math.exp(sign * delta):.6f}")
    return estimates(d)


if __name__ == "__main__":
    for label, value in analyse(HERE / "restarts").items():
        print(f"{label} = {value:.8f}")
