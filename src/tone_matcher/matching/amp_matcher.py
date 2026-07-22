"""Matching espectral fino — só para a NUX MG-30 (34 amps, EQ paramétrico).

Compara o envelope de bandas do stem de guitarra isolado contra as curvas
de referência de docs/amp_reference_curves/ via distância cosseno. Nunca
falha silenciosamente: confiança abaixo do limiar vira aviso explícito.
"""

from __future__ import annotations

from tone_matcher.matching.similarity import cosine_distance
from tone_matcher.models.schemas import AmpMatch, AudioFeatures

DEFAULT_CONFIDENCE_THRESHOLD = 0.6


def match_amp(
    features: AudioFeatures,
    reference_curves: dict[str, dict[str, float]],
    *,
    confidence_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
) -> AmpMatch:
    if not reference_curves:
        raise ValueError("Nenhuma curva de referência fornecida para o matching")

    distances = {
        amp_id: cosine_distance(features.band_energy_ratio, curve)
        for amp_id, curve in reference_curves.items()
    }
    best_amp_id = min(distances, key=lambda amp_id: distances[amp_id])
    confidence = max(0.0, 1.0 - distances[best_amp_id])

    warning = None
    if confidence < confidence_threshold:
        warning = (
            f"Confiança baixa ({confidence:.0%}) para '{best_amp_id}' — "
            "revisar manualmente antes de configurar a MG-30."
        )

    return AmpMatch(amp_id=best_amp_id, confidence_score=confidence, warning=warning)
