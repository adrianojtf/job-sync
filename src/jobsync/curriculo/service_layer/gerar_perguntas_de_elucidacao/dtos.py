"""DTO de input para o caso de uso GerarPerguntasDeElucidacao."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada


@dataclass(frozen=True)
class GerarPerguntasDeElucidacaoInputDto:
    """O achado, a experiência em edição (nula para resumo e tecnologias) e a vaga."""

    achado: AchadoAts
    experiencia: ExperienciaAdaptada | None
    contexto: ContextoVaga
