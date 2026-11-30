"""DTOs do caso de uso AplicarAdicaoDeSkillNoPerfil."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.perfil_estruturado.domain.perfil_estruturado import PerfilEstruturado


@dataclass(frozen=True)
class SubstituicaoDeResponsabilidade:
    """Uma responsabilidade da experiência e a reescrita que o candidato aceitou."""

    original: str
    nova: str


@dataclass(frozen=True)
class AplicarAdicaoDeSkillNoPerfilInputDto:
    """A skill adicionada, a experiência do perfil que a recebe e as reescritas aceitas."""

    perfil_identificador: str
    experiencia_indice: int
    skill: str
    substituicoes: tuple[SubstituicaoDeResponsabilidade, ...] = ()


@dataclass(frozen=True)
class AplicarAdicaoDeSkillNoPerfilOutputDto:
    """O perfil e os textos originais que não foram achados na experiência (a skill foi gravada)."""

    perfil: PerfilEstruturado
    substituicoes_nao_encontradas: tuple[str, ...] = ()
