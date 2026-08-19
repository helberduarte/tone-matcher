"""Classificação de efeitos específicos do NUX MG-30 (CMP/RVB/EFX) a partir
de AudioFeatures — ids reais do catálogo em
docs/hardware_specs/nux_mg30_effects_catalog.yaml.

Nunca escolhe WAH, EQ, MOD ou DLY automaticamente: distinguir varredura de
wah, tipo de modulação (chorus/flanger/phaser/...) ou tipo de delay exigiria
detectores de áudio que o projeto não tem — melhor catalogar e deixar
desligado do que escolher por adivinhação (mesma filosofia de
"nunca inventar o que não dá pra medir" já usada em aux_send_estimator.py).
"""

from __future__ import annotations

from tone_matcher.models.schemas import AudioFeatures

_MIN_CREST_DB = 0.0
_MAX_CREST_DB = 20.0
_REVERB_TAIL_CAP_S = 1.5
_BRIGHTNESS_THRESHOLD = 0.15
_FAST_ATTACK_MS = 5.0
_DRIVE_ENABLE_THRESHOLD_PCT = 15.0

# Ordenado por intensidade de drive (intensity_rank no catálogo). red_fuzz
# (rank 14) e touch_wah ficam de fora — ver nux_mg30_effects_catalog.yaml.
_DRIVE_LADDER = (
    "katana_boost",
    "rc_boost",
    "ac_boost",
    "morning_drv",
    "st_singer",
    "red_dirt",
    "blues_drv",
    "t_scream",
    "dist_plus",
    "crunch",
    "dist_one",
    "eat",
    "muff_fuzz",
)


def _drive_intensity_percent(features: AudioFeatures) -> float:
    crest = max(_MIN_CREST_DB, min(_MAX_CREST_DB, features.crest_factor_db))
    return (_MAX_CREST_DB - crest) / _MAX_CREST_DB * 100


def select_compressor(features: AudioFeatures) -> str:
    """Rose (vintage/colorido) vs K Comp (transparente) vs Studio Comp
    (cirúrgico) — ver character no catálogo.

    Heurística: sinal já denso (crest baixo) precisa de controle fino de
    múltiplos estágios -> Studio Comp. Ataque rápido/percussivo com
    dinâmica bem preservada (crest alto) -> Rose (colorido, "estalado",
    bom pra funk/percussivo, conforme a proposta do efeito no manual).
    Meio-termo -> K Comp, escolha transparente seguindo o mesmo padrão
    do restante do pipeline (nunca inventa, cai no default mais seguro).
    """
    if features.crest_factor_db < 8.0:
        return "studio_comp"
    if features.attack_ms < _FAST_ATTACK_MS and features.crest_factor_db > 12.0:
        return "rose"
    return "k_comp"


def select_reverb(features: AudioFeatures) -> str | None:
    """Estende os 4 tiers por cauda (spring/room/plate/hall) já usados no
    mapper com um sinal de brilho espectral (band_energy_ratio.brilliance)
    pra decidir entre as 6 opções reais do catálogo (adiciona shimmer/damp)."""
    tail = features.reverb_tail_s
    if tail <= 0.0:
        return None

    is_bright = features.band_energy_ratio.get("brilliance", 0.0) > _BRIGHTNESS_THRESHOLD

    if tail <= 0.15:
        return "spring" if features.crest_factor_db > 10.0 else "room"
    if tail <= 0.4:
        return "room"
    if tail <= 0.8:
        return "plate" if is_bright else "damp"
    if tail <= _REVERB_TAIL_CAP_S:
        return "hall"
    return "shimmer" if is_bright else "hall"


def select_drive(features: AudioFeatures) -> str | None:
    """Bloco EFX — não existia no mapper antes deste catálogo. Escala de
    intensidade construída a partir do mesmo sinal (crest factor invertido)
    já usado por _drive_gain_percent() no mapper. Abaixo do threshold,
    o timbre é essencialmente limpo — nenhum pedal de drive é ligado
    (nunca empilha um efeito que o áudio não sugere)."""
    intensity = _drive_intensity_percent(features)
    if intensity < _DRIVE_ENABLE_THRESHOLD_PCT:
        return None

    span = 100.0 - _DRIVE_ENABLE_THRESHOLD_PCT
    position = (intensity - _DRIVE_ENABLE_THRESHOLD_PCT) / span
    index = min(len(_DRIVE_LADDER) - 1, int(position * len(_DRIVE_LADDER)))
    return _DRIVE_LADDER[index]
