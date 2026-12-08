"""Caso de uso: gravar no perfil a skill adicionada e as reescritas aceitas (JOB-0050).

Só grava com `gravar_elucidacoes_no_perfil` ligado. A regra de veracidade da proposta vale de novo aqui,
e o perfil é salvo uma única vez, então um item inválido não deixa gravação parcial.
"""
from __future__ import annotations

import logging

from jobsync.perfil_estruturado.domain.exceptions import PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.domain.perfil_estruturado import OrigemSkill
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil.dtos import (
    AplicarAdicaoDeSkillNoPerfilInputDto,
    AplicarAdicaoDeSkillNoPerfilOutputDto,
)
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil.validator import (
    AplicarAdicaoDeSkillNoPerfilInputValidator,
)

logger = logging.getLogger(__name__)


class AplicarAdicaoDeSkillNoPerfil:
    def __init__(self, repositorio: PerfilEstruturadoRepository) -> None:
        self._repositorio = repositorio

    def executar(self, input_dto: AplicarAdicaoDeSkillNoPerfilInputDto) -> AplicarAdicaoDeSkillNoPerfilOutputDto:
        AplicarAdicaoDeSkillNoPerfilInputValidator.validar(input_dto)
        perfil = self._repositorio.buscar_por_perfil(input_dto.perfil_identificador)
        if perfil is None:
            raise PerfilEstruturadoNaoEncontrado()
        if not perfil.gravar_elucidacoes_no_perfil:
            return AplicarAdicaoDeSkillNoPerfilOutputDto(perfil)

        indice = input_dto.experiencia_indice
        atualizado = perfil.com_skill_na_experiencia(indice, input_dto.skill.strip(), OrigemSkill.ADICIONADA_ATS)
        nao_encontradas: list[str] = []
        for substituicao in input_dto.substituicoes:
            if atualizado.experiencias[indice].tem_responsabilidade(substituicao.original):
                atualizado = atualizado.com_responsabilidade_substituida(
                    indice, substituicao.original, substituicao.nova.strip()
                )
            else:
                nao_encontradas.append(substituicao.original)
        if nao_encontradas:
            logger.warning("Substituições não encontradas no perfil (quantidade=%d).", len(nao_encontradas))
        salvo = self._repositorio.salvar(atualizado.com_tecnologias_das_experiencias())
        return AplicarAdicaoDeSkillNoPerfilOutputDto(salvo, tuple(nao_encontradas))
