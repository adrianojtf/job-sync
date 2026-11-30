"""DTO de input para o caso de uso ProporEncaixeDeSkill."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.adicao_de_skill import ExperienciaParaEncaixe
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga


@dataclass(frozen=True)
class ProporEncaixeDeSkillInputDto:
    """A skill a incluir, as experiências marcadas pelo candidato e a vaga."""

    skill: str
    experiencias: tuple[ExperienciaParaEncaixe, ...]
    contexto: ContextoVaga
