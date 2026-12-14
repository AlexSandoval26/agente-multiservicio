import numpy as np

from evaluation.history_round import ACCEPTANCE, CUSTOMER, add_field
from evaluation.profile_round import paired_intervals
from preparation.acceptance import ACCEPT, MONTHS
from preparation.payment_behavior import COUNT, OTHER


def test_contrasts():
    configs = {n: {"recipe": str(n), "branches": {"base": {"columns": fields}}}
               for n, fields in [(11, ["base"]), (28, ["base", OTHER])]}
    for n, parent, field in ACCEPTANCE + CUSTOMER:
        configs[n] = add_field(configs[parent], n, parent, field)
    assert configs[31]["branches"]["base"]["columns"] == ["base", OTHER, MONTHS, ACCEPT]
    assert configs[41]["branches"]["base"]["columns"] == ["base", COUNT, OTHER]
    assert configs[28]["branches"]["base"]["columns"] == ["base", OTHER]


def test_direction_of_paired_effects():
    y = np.array([1, 0, 1, 0])
    ids = np.array([1, 1, 2, 2])
    values = paired_intervals(ids, y, [y, 1-y, y], repetitions=25, pairs=[(2, 1), (1, 2)])
    np.testing.assert_allclose(values, [[1, 1], [-1, -1]])
