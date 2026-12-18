"""Independent checks on the eight-pair randomization analysis. No GPU or network."""

import math
from pathlib import Path

import pytest
import restarts as r


def test_draw_and_endpoints() -> None:
    assert len(set(r.ASSIGNMENTS)) == math.comb(8, 4) == 70
    assert r.ORDER == (-1, -1, 1, -1, 1, -1, 1, 1)
    assert r.p_value([0.0] * 8, r.ORDER) == 1
    # A constant position effect cancels exactly against the reversed pairs.
    for s in r.ASSIGNMENTS:
        d = [math.log(1.1) + x * math.log(1.05) for x in s]
        answer = r.estimates(d, s)
        assert answer["p"] == pytest.approx(2 / 70)
        assert answer["second/first"] == pytest.approx(1.1)
        for k in ("B/A", "upper", "lower"):
            assert answer[k] == pytest.approx(1.05)
        assert r.p_value(d, s, math.log(1.05)) == 1


def test_interval_by_inverting_every_assignment() -> None:
    d = [-0.08, -0.07, 0, -0.02, 0.05, 0.01, 0, 0.17]
    for s in r.ASSIGNMENTS:
        result = r.estimates(d, s)
        lo, hi = (math.log(result[k]) for k in ("lower", "upper"))
        assert lo <= math.log(result["B/A"]) <= hi
        assert r.p_value(d, s, lo - 1e-7) < 0.05
        assert r.p_value(d, s, hi + 1e-7) < 0.05
        for t in (lo, (lo + hi) / 2, hi):
            assert r.p_value(d, s, t) > 0.05


def test_inputs_and_pair_integrity(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="eight finite"):
        r.estimates([0.1] * 7)
    with pytest.raises(ValueError, match="eight finite"):
        r.estimates([0.1] * 7 + [math.nan])
    with pytest.raises(ValueError, match="four pairs"):
        r.estimates([0.1] * 8, (1,) * 8)
    with pytest.raises(ValueError, match="preassigned"):
        r.analyse(tmp_path)
    for i, sign in enumerate(r.ORDER, start=1):
        raw = (r.HERE / ("ab.json" if sign > 0 else "reverse.json")).read_bytes()
        (tmp_path / f"pair-{i:02}.json").write_bytes(raw)
    with pytest.raises(ValueError, match="Duplicate"):
        r.analyse(tmp_path)
    with pytest.raises(ValueError, match="launch"):
        r.rates(tmp_path / "pair-01.json", 1)


def test_recorded_pairs_if_present() -> None:
    root = r.HERE / "restarts"
    if not any(root.glob("pair-*.json")):
        pytest.skip("Pre-registration has no recorded pairs")
    result = r.analyse(root)
    assert result["lower"] <= result["B/A"] <= result["upper"]
    assert 2 / 70 <= result["p"] <= 1
