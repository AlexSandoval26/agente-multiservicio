import pytest

from contracts.population import default_profile, validate_profile
from contracts.recipe import load
from shared.provenance import SERVICE


@pytest.mark.parametrize("section,change", [
    ("split", {"train": ["202310", "202308"]}),
    ("split", {"validation": ["202310"]}),
    ("split", {"validation": ["202311", "202311"]}),
    ("split", {"train": ["202307"]}),
    ("split", {"train": []}),
    ("split", {"validation": ["202312"]}),
    ("split", {"test": ["202311"]}),
    ("split", {"oot": ["202312"]}),
    ("sampling", {"test": {"strategy": "random", "fraction": .5, "seed": 0}}),
    ("sampling", {"train": {"strategy": "random", "fraction": 0, "seed": 0}}),
    ("sampling", {"train": {"strategy": "random", "fraction": 2, "seed": 0}}),
    ("sampling", {"validation": {"strategy": "grouped", "fraction": .5, "seed": 1}}),
    ("cross_validation", {"strategy": "temporal", "folds": 3}),
    ("cross_validation", {"strategy": "kfold", "folds": 2}),
    ("cross_validation", {"strategy": "none", "folds": 5}),
])
def test_invalid_profile(section, change):
    profile = default_profile("sample:v1")
    profile[section].update(change)
    with pytest.raises(ValueError):
        validate_profile(profile, "sample:v1")


def test_different_dataset():
    with pytest.raises(ValueError, match="dataset"):
        validate_profile(load(SERVICE / "population.toml"), "other:v1")
