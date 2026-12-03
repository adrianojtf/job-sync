"""Caso de uso: analisar a descrição de uma vaga antes de o candidato pedir a adaptação.

Aquece o cache do analisador: quando a adaptação ou o ATS pedem a mesma vaga, a análise já está pronta
(ou em andamento, e quem pede espera por ela). A pré-análise nunca vira erro para quem a pediu: falha
só gera um aviso no log, sem texto da vaga nem mensagem do erro.
"""
from __future__ import annotations

import logging

from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort
from jobsync.vaga.service_layer.pre_analisar_vaga.dtos import PreAnalisarVagaInputDto
from jobsync.vaga.service_layer.pre_analisar_vaga.validator import PreAnalisarVagaInputValidator

logger = logging.getLogger(__name__)


class PreAnalisarVaga:
    def __init__(self, analisador: JobDescriptionAnalyzerPort) -> None:
        self._analisador = analisador

    def executar(self, input_dto: PreAnalisarVagaInputDto) -> None:
        PreAnalisarVagaInputValidator.validar(input_dto)
        try:
            self._analisador.analisar(input_dto.descricao_vaga)
        except Exception as erro:
            logger.warning(
                "A pré-análise da vaga ficou indisponível (%s): usuario=%s",
                type(erro).__name__,
                input_dto.perfil_identificador,
            )
