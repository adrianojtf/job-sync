"""Caso de uso: gravar no perfil a skill adicionada pelo ATS e as reescritas aceitas."""

from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil.dtos import (
    AplicarAdicaoDeSkillNoPerfilInputDto,
    AplicarAdicaoDeSkillNoPerfilOutputDto,
    SubstituicaoDeResponsabilidade,
)
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil.service import (
    AplicarAdicaoDeSkillNoPerfil,
)

__all__ = [
    "AplicarAdicaoDeSkillNoPerfil",
    "AplicarAdicaoDeSkillNoPerfilInputDto",
    "AplicarAdicaoDeSkillNoPerfilOutputDto",
    "SubstituicaoDeResponsabilidade",
]
