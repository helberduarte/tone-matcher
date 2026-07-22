"""Distância espectral (cosseno) entre dois vetores de energia por banda.

Usado pelo amp_matcher (guitarra, MG-30) para comparar o envelope do stem
isolado contra as curvas de referência em docs/amp_reference_curves/.
"""

from __future__ import annotations

import numpy as np


def cosine_distance(a: dict[str, float], b: dict[str, float]) -> float:
    keys = sorted(set(a) | set(b))
    vec_a = np.array([a.get(key, 0.0) for key in keys])
    vec_b = np.array([b.get(key, 0.0) for key in keys])

    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 1.0

    cosine_similarity = float(np.dot(vec_a, vec_b) / (norm_a * norm_b))
    return max(0.0, 1.0 - cosine_similarity)
