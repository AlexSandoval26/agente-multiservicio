import pandas as pd
import pytest

from validation.feature_stats import assign, association, describe, divergence, intervals, redundancy, vif


def test_bins_preserve_zero_missing_new_values_and_boundaries():
    x = pd.Series([None, 0, 1, 1, 2, 3, 4, 5], name="pago_1m")
    scheme = intervals(x)
    assert len(set(scheme["cuts"])) == len(scheme["cuts"])
    assert assign(pd.Series([None, 0, -10, scheme["cuts"][0], 999]), scheme).tolist() == [
        0, 1, 2, 2, len(scheme["labels"]) - 1]
    stats = describe(x, scheme)
    assert stats["counts"][:2] == [1, 1]
    assert sum(stats["shares"]) == 1
    assert stats["variance"] == pytest.approx(x.var(ddof=0))
    for data, status in [([None, None], "vacía"), ([0, 0], "constante"), ([1, 1], "constante")]:
        s = pd.Series(data, name="pago", dtype=float)
        assert describe(s, intervals(s))["status"] == status
        assert assign(pd.Series([6]), intervals(s))[0] == len(intervals(s)["labels"]) - 1
    assert assign(pd.Series([3, 2]), intervals(x.rename("meses_pago"))).tolist() == [4, 3]


def test_drift_identical_shift_and_disjoint():
    same = divergence([0, 1], [0, 1])
    assert same["psi"] == same["js"] == 0
    shifted = divergence([.75, .25], [.25, .75])
    assert shifted["psi"] == pytest.approx(1.09861228866811)
    assert shifted["js"] == pytest.approx(.188721875540867)
    disjoint = divergence([1, 0], [0, 1])
    assert disjoint["js"] == 1 and disjoint["psi"] is None and disjoint["reason"]


def test_independence_inverse_separation_and_single_class():
    x = pd.Series([1, 1, 0, 0], name="meses_observados")
    scheme = intervals(x)
    counts = describe(x, scheme)["counts"]
    balanced = association(x, pd.Series([1, 0, 1, 0]), scheme, counts)
    assert balanced["iv"] == balanced["mi"] == balanced["point"] == 0
    inverse = association(x, 1 - x, scheme, counts)
    assert inverse["point"] == inverse["spearman"] == -1
    assert inverse["mi"] == 1 and inverse["iv"] is None
    assert inverse["woe_status"] == ["Vacío", "+∞", "−∞", "Vacío"]
    one = association(x, pd.Series([0] * 4), scheme, counts)
    assert one["iv"] is one["point"] is one["mi"] is None and one["reason"]


def test_missing_bin_contributes_to_iv_but_not_correlation():
    x = pd.Series([None] * 4 + [2] * 4, name="pago")
    y = pd.Series([1, 1, 1, 0, 0, 0, 0, 1])
    scheme = intervals(x)
    metrics = association(x, y, scheme, describe(x, scheme)["counts"])
    assert metrics["excluded"] == 4 and metrics["point"] is None
    assert metrics["woe"][0] == pytest.approx(1.09861228866811)
    assert metrics["iv"] == pytest.approx(1.09861228866811)
    assert metrics["mi"] == pytest.approx(.188721875540867)


def test_pairwise_and_complete_cases():
    x = pd.DataFrame({"a": [1, 1, 2, 2, None], "b": [0, 1, 0, 1, 1], "c": [0] * 5})
    metrics = redundancy(x)
    assert metrics["pairs"]["a"]["b"] == 4
    assert metrics["spearman"]["a"]["b"] == metrics["pearson"]["a"]["b"] == 0
    assert metrics["pearson"]["c"]["b"] is None
    assert metrics["vif"]["coverage"] == .8
    assert metrics["vif"]["values"] == {"a": 1, "b": 1, "c": None}
    dup = vif(x.assign(d=x.a * 1000))
    assert dup["values"]["a"] is None and "exacta" in dup["reasons"]["d"]
    assert dup["values"]["b"] == pytest.approx(1)
    assert vif(x[["b"]])["values"]["b"] == 1
