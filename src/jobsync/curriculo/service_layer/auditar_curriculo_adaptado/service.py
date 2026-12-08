"""Caso de uso: auditar, sem IA, o rascunho do currículo adaptado em edição (JOB-0053).

A tela chama a auditoria a cada edição para atualizar as pendências. Tudo é local e síncrono: o
perfil vem do repositório e a análise da vaga vem do cliente. Só contagens vão para o log.
"""
from __future__ import annotations

import logging
from datetime import date

from jobsync.curriculo.domain.auditoria_do_curriculo import AuditoriaDoCurriculo
from jobsync.curriculo.domain.pendencia_do_curriculo import PendenciaDoCurriculo, resumo_para_log
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.curriculo.service_layer.auditar_curriculo_adaptado.dtos import AuditarCurriculoInputDto
from jobsync.curriculo.service_layer.auditar_curriculo_adaptado.validator import AuditarCurriculoInputValidator
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado.exceptions import (
    PerfilDeOrigemNaoEncontrado,
)

logger = logging.getLogger(__name__)


class AuditarCurriculoAdaptado:
    def __init__(self, perfis: PerfilDeOrigemPort, auditoria: AuditoriaDoCurriculo | None = None) -> None:
        self._perfis = perfis
        self._auditoria = auditoria or AuditoriaDoCurriculo()

    def executar(self, input_dto: AuditarCurriculoInputDto) -> tuple[PendenciaDoCurriculo, ...]:
        AuditarCurriculoInputValidator.validar(input_dto)
        perfil = self._perfis.buscar(input_dto.perfil_identificador)
        if perfil is None:
            raise PerfilDeOrigemNaoEncontrado()
        pendencias = self._auditoria.auditar(
            input_dto.rascunho, perfil, input_dto.analise_vaga, input_dto.data_referencia or date.today()
        )
        logger.info("Auditoria sob demanda: %s.", resumo_para_log(pendencias))
        return pendencias
