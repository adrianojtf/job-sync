"""DTO de input para o caso de uso GerarPerguntasDeCompletude."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.vaga import AnaliseVaga


@dataclass(frozen=True)
class GerarPerguntasDeCompletudeInputDto:
    perfil_identificador: str
    analise_vaga: AnaliseVaga
    """A análise devolvida na adaptação; reenviada pelo cliente para não chamar a IA de novo."""
