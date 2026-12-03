"""DTOs para o caso de uso AvaliarCoerenciaCurriculoAdaptado."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado


@dataclass(frozen=True)
class AvaliarCoerenciaInputDto:
    perfil_identificador: str
    descricao_vaga: str
    idioma_alvo: str
    rascunho: RascunhoCurriculoAdaptado
    """O rascunho como está na tela de revisão, com as edições ainda não salvas."""
