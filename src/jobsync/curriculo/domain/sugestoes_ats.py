"""Value Object: sugestões de ATS separadas em ajuste de redação e lacuna real (JOB-0048)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SugestoesAts:
    ajustes_de_redacao: tuple[str, ...] = ()
    """O candidato tem a experiência e pode torná-la explícita no currículo."""
    lacunas: tuple[str, ...] = ()
    """Sem evidência no currículo: nada a reescrever, e nada pode ser afirmado."""

    @property
    def todas(self) -> tuple[str, ...]:
        return self.ajustes_de_redacao + self.lacunas
