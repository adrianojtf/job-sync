"""Caso de uso: propor onde uma skill do ATS cabe nas responsabilidades existentes (JOB-0050).

Nada é persistido: o candidato vê o antes e o depois e só o que ele aceita é aplicado. A veracidade
não depende do prompt: a proposta que não só acrescenta a skill ao texto original é descartada aqui,
e o texto original sempre vem do dado enviado, nunca da IA.
"""
from __future__ import annotations

import logging

from jobsync.curriculo.domain.adicao_de_skill import PropostaDeEncaixe, reescrita_so_acrescenta_a_skill
from jobsync.curriculo.domain.encaixador_de_skill_port import EncaixadorDeSkillPort
from jobsync.curriculo.service_layer.propor_encaixe_de_skill.dtos import ProporEncaixeDeSkillInputDto
from jobsync.curriculo.service_layer.propor_encaixe_de_skill.validator import (
    ProporEncaixeDeSkillInputValidator,
)
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel

logger = logging.getLogger(__name__)


class ProporEncaixeDeSkill:
    def __init__(self, encaixador: EncaixadorDeSkillPort) -> None:
        self._encaixador = encaixador

    def executar(self, input_dto: ProporEncaixeDeSkillInputDto) -> tuple[PropostaDeEncaixe, ...]:
        ProporEncaixeDeSkillInputValidator.validar(input_dto)
        skill = input_dto.skill.strip()
        experiencias = {e.indice: e for e in input_dto.experiencias if e.responsabilidades}
        if not experiencias:
            return ()
        try:
            propostas = self._encaixador.propor(skill, tuple(experiencias.values()), input_dto.contexto)
        except (RuntimeError, ValueError) as erro:
            raise SugestaoIAIndisponivel() from erro

        validas: dict[int, PropostaDeEncaixe] = {}
        descartadas = 0
        for proposta in propostas:
            experiencia = experiencias.get(proposta.indice_experiencia)
            if experiencia is None or proposta.indice_experiencia in validas:
                descartadas += 1
                continue
            if not 0 <= proposta.indice_responsabilidade < len(experiencia.responsabilidades):
                descartadas += 1
                continue
            original = experiencia.responsabilidades[proposta.indice_responsabilidade]
            if not reescrita_so_acrescenta_a_skill(original, proposta.reescrita, skill):
                descartadas += 1
                continue
            validas[proposta.indice_experiencia] = PropostaDeEncaixe(
                proposta.indice_experiencia, proposta.indice_responsabilidade, original, proposta.reescrita
            )
        nivel = logging.WARNING if descartadas else logging.INFO
        logger.log(nivel, "Encaixe de skill proposto (propostas=%d, descartadas=%d).", len(validas), descartadas)
        return tuple(validas.values())
