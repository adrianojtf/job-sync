"""Caso de uso: obter a análise guardada junto da vaga."""
from __future__ import annotations

from jobsync.vaga.domain.analise_de_vaga_repository import AnaliseDeVagaRepository
from jobsync.vaga.domain.exceptions import AnaliseDaVagaNaoEncontrada, VagaNaoEncontrada
from jobsync.vaga.domain.vaga import Vaga
from jobsync.vaga.service_layer.obter_analise_da_vaga.dtos import ObterAnaliseDaVagaInputDto
from jobsync.vaga.service_layer.obter_analise_da_vaga.validator import (
    ObterAnaliseDaVagaInputValidator,
)


class ObterAnaliseDaVaga:
    def __init__(self, repositorio: AnaliseDeVagaRepository) -> None:
        self._repositorio = repositorio

    def executar(self, input_dto: ObterAnaliseDaVagaInputDto) -> Vaga:
        ObterAnaliseDaVagaInputValidator.validar(input_dto)
        vaga = self._repositorio.obter(input_dto.vaga_id, input_dto.perfil_identificador)
        if vaga is None:
            raise VagaNaoEncontrada()
        if vaga.analise_vaga is None:
            raise AnaliseDaVagaNaoEncontrada()
        return vaga
