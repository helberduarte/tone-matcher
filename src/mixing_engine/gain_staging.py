"""Traduz loudness relativo de cada canal em dB sugerido de fader.

Decisão de 2026-07-23: sem uma faixa completa (vocal/bateria) no pipeline,
a referência de 0dB é sempre o canal mais alto entre os instrumentos
processados na sessão — não um canal fixo. Sessões com um único
instrumento produzem fader 0dB (limitação conhecida, documentada, não erro).
"""

from __future__ import annotations

_DEFAULT_MIN_DB = -60.0
_DEFAULT_MAX_DB = 10.0


def suggest_fader_db(
    loudness_by_channel: dict[str, float],
    *,
    min_db: float = _DEFAULT_MIN_DB,
    max_db: float = _DEFAULT_MAX_DB,
) -> dict[str, float]:
    if not loudness_by_channel:
        raise ValueError("Nenhum canal fornecido para o gain staging")

    reference_db = max(loudness_by_channel.values())
    return {
        channel: max(min_db, min(max_db, loudness - reference_db))
        for channel, loudness in loudness_by_channel.items()
    }
