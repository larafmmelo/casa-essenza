from app.services.palate_service import compute_match_percent

UNIFORM_50 = {"acidity": 50, "body": 50, "sweetness": 50, "intensity": 50, "complexity": 50}
UNIFORM_0 = dict.fromkeys(UNIFORM_50, 0)
UNIFORM_100 = dict.fromkeys(UNIFORM_50, 100)


def test_identical_profiles_match_100_percent() -> None:
    assert compute_match_percent(UNIFORM_50, UNIFORM_50) == 100


def test_opposite_extremes_match_0_percent() -> None:
    assert compute_match_percent(UNIFORM_0, UNIFORM_100) == 0


def test_documented_example_matches_88_percent() -> None:
    preferences = {"acidity": 80, "body": 60, "sweetness": 20, "intensity": 40, "complexity": 70}
    attributes = {"acidity": 60, "body": 60, "sweetness": 40, "intensity": 40, "complexity": 50}

    assert compute_match_percent(preferences, attributes) == 88


def test_match_is_symmetric() -> None:
    first = {"acidity": 10, "body": 90, "sweetness": 30, "intensity": 70, "complexity": 45}
    second = {"acidity": 60, "body": 20, "sweetness": 80, "intensity": 15, "complexity": 95}

    assert compute_match_percent(first, second) == compute_match_percent(second, first)


def test_only_difference_counts_not_direction() -> None:
    preferences = {"acidity": 50, "body": 50, "sweetness": 50, "intensity": 50, "complexity": 50}
    above = {**preferences, "acidity": 70}
    below = {**preferences, "acidity": 30}

    assert compute_match_percent(preferences, above) == compute_match_percent(preferences, below)
