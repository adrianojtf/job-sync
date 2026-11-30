"""DTO de input para o caso de uso RedigirElucidacao."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import RespostaDoCandidato
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada


@dataclass(frozen=True)
class RedigirElucidacaoInputDto:
    """O achado, a experiência em edição (nula para resumo), o que o candidato respondeu e a vaga."""

    achado: AchadoAts
    experiencia: ExperienciaAdaptada | None
    respostas: tuple[RespostaDoCandidato, ...]
    contexto: ContextoVaga
