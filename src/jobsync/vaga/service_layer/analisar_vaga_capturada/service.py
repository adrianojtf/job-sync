"""Caso de uso: analisar uma vaga capturada e guardar a análise junto da descrição."""
from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timezone

from jobsync.vaga.domain.analise_de_vaga_repository import AnaliseDeVagaRepository
from jobsync.vaga.domain.exceptions import VagaNaoEncontrada
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort
from jobsync.vaga.domain.vaga import Vaga
from jobsync.vaga.service_layer.analisar_vaga_capturada.dtos import AnalisarVagaCapturadaInputDto
from jobsync.vaga.service_layer.analisar_vaga_capturada.exceptions import AnaliseDaVagaIndisponivel
from jobsync.vaga.service_layer.analisar_vaga_capturada.validator import (
    AnalisarVagaCapturadaInputValidator,
)

logger = logging.getLogger(__name__)


def _agora() -> datetime:
    return datetime.now(timezone.utc)


class AnalisarVagaCapturada:
    """Analisar de novo substitui a análise anterior; a falha do analisador não guarda nada."""

    def __init__(
        self,
        repositorio: AnaliseDeVagaRepository,
        analisador: JobDescriptionAnalyzerPort,
        agora: Callable[[], datetime] = _agora,
    ) -> None:
        self._repositorio = repositorio
        self._analisador = analisador
        self._agora = agora

    def executar(self, input_dto: AnalisarVagaCapturadaInputDto) -> Vaga:
        AnalisarVagaCapturadaInputValidator.validar(input_dto)
        vaga = self._repositorio.obter(input_dto.vaga_id, input_dto.perfil_identificador)
        if vaga is None:
            raise VagaNaoEncontrada()
        try:
            analise = self._analisador.analisar(vaga.texto_descricao)
        except (RuntimeError, ValueError) as erro:
            logger.warning("Falha ao analisar a vaga %s.", vaga.id)
            raise AnaliseDaVagaIndisponivel() from erro
        momento = self._agora()
        self._repositorio.salvar_analise(vaga.id, analise, momento)
        logger.info("Vaga %s analisada: %d requisitos.", vaga.id, len(analise.requisitos))
        return replace(vaga, analise_vaga=analise, analisada_em=momento)
