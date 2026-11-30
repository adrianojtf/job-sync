"""Caso de uso: excluir manualmente uma vaga capturada, com a descrição e a análise."""
from __future__ import annotations

import logging

from jobsync.vaga.domain.analise_de_vaga_repository import AnaliseDeVagaRepository
from jobsync.vaga.domain.exceptions import VagaNaoEncontrada
from jobsync.vaga.service_layer.excluir_vaga_capturada.dtos import ExcluirVagaCapturadaInputDto
from jobsync.vaga.service_layer.excluir_vaga_capturada.validator import (
    ExcluirVagaCapturadaInputValidator,
)

logger = logging.getLogger(__name__)


class ExcluirVagaCapturada:
    """A candidatura criada a partir da vaga permanece."""

    def __init__(self, repositorio: AnaliseDeVagaRepository) -> None:
        self._repositorio = repositorio

    def executar(self, input_dto: ExcluirVagaCapturadaInputDto) -> None:
        ExcluirVagaCapturadaInputValidator.validar(input_dto)
        if not self._repositorio.excluir(input_dto.vaga_id, input_dto.perfil_identificador):
            raise VagaNaoEncontrada()
        logger.info("Vaga %s excluída.", input_dto.vaga_id)
