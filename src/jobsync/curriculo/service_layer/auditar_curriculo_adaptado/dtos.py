"""DTOs do caso de uso AuditarCurriculoAdaptado."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado
from jobsync.vaga import AnaliseVaga


@dataclass(frozen=True)
class AuditarCurriculoInputDto:
    perfil_identificador: str
    rascunho: RascunhoCurriculoAdaptado
    """O rascunho como está na tela de revisão, com as edições ainda não salvas."""
    analise_vaga: AnaliseVaga
    """A análise devolvida na adaptação; reenviada pelo cliente para não chamar a IA de novo."""
    data_referencia: date | None = None
