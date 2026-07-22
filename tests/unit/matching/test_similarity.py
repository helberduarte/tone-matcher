import pytest

from tone_matcher.matching.similarity import cosine_distance


def test_identical_vectors_have_zero_distance():
    a = {"bass": 0.3, "mid": 0.4, "presence": 0.2, "brilliance": 0.1}

    assert cosine_distance(a, dict(a)) == pytest.approx(0.0, abs=1e-9)


def test_orthogonal_vectors_have_distance_near_one():
    a = {"bass": 1.0, "mid": 0.0}
    b = {"bass": 0.0, "mid": 1.0}

    assert cosine_distance(a, b) == pytest.approx(1.0, abs=1e-9)


def test_zero_vector_returns_max_distance():
    a = {"bass": 0.0, "mid": 0.0}
    b = {"bass": 0.5, "mid": 0.5}

    assert cosine_distance(a, b) == 1.0


def test_similar_but_not_identical_vectors_have_small_distance():
    a = {"bass": 0.3, "mid": 0.45, "presence": 0.25}
    b = {"bass": 0.32, "mid": 0.43, "presence": 0.25}

    distance = cosine_distance(a, b)

    assert 0.0 <= distance < 0.05
