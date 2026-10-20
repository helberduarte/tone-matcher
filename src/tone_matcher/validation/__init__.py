"""Validação do patch final de uma pedaleira contra os YAMLs de docs/hardware_specs/.

Checa estrutura (blocos, modelos, parâmetros, faixas), nunca o som. As regras
vêm sempre dos YAMLs — nenhum range ou modelo de hardware é duplicado aqui.
"""

from tone_matcher.validation.models import PatchIssue, Severity
from tone_matcher.validation.patch_validator import validate_patch

__all__ = ["PatchIssue", "Severity", "validate_patch"]
