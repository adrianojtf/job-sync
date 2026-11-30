"""Resultado da detecção do idioma de uma descrição de vaga."""
from __future__ import annotations

import math
from dataclasses import dataclass

from jobsync.shared_kernel.domain.rotulos_blocos_experiencia import IDIOMAS_SUPORTADOS

IDIOMA_PADRAO = "pt"


@dataclass(frozen=True)
class IdiomaDetectado:
    """Idioma sugerido para o currículo. `detectado` é falso quando caiu no padrão."""

    idioma: str
    confianca: float
    detectado: bool

    def __post_init__(self) -> None:
        if self.idioma not in IDIOMAS_SUPORTADOS:
            raise ValueError(f"O idioma deve ser um destes: {', '.join(IDIOMAS_SUPORTADOS)}.")
        if not math.isfinite(self.confianca) or not 0 <= self.confianca <= 1:
            raise ValueError("A confiança da detecção deve estar entre 0 e 1.")

    @classmethod
    def padrao(cls, confianca: float = 0.0) -> "IdiomaDetectado":
        return cls(idioma=IDIOMA_PADRAO, confianca=confianca, detectado=False)
