"""Caso de uso: gerar as perguntas que o candidato responde para resolver um achado do ATS (JOB-0049).

Nada é persistido. Falha ou formato inesperado da IA viram `SugestaoIAIndisponivel` (502 na API):
a edição do currículo continua sem a elucidação.
"""
from __future__ import annotations

from jobsync.curriculo.domain.elucidacao import PerguntaDeElucidacao, perguntas_do_achado
from jobsync.curriculo.domain.elucidacao_ports import GeradorDePerguntasDeElucidacaoPort
from jobsync.curriculo.service_layer.gerar_perguntas_de_elucidacao.dtos import (
    GerarPerguntasDeElucidacaoInputDto,
)
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel


class GerarPerguntasDeElucidacao:
    def __init__(self, gerador: GeradorDePerguntasDeElucidacaoPort) -> None:
        self._gerador = gerador

    def executar(self, input_dto: GerarPerguntasDeElucidacaoInputDto) -> tuple[PerguntaDeElucidacao, ...]:
        try:
            perguntas = self._gerador.gerar(input_dto.achado, input_dto.experiencia, input_dto.contexto)
            return perguntas_do_achado(input_dto.achado.destino, perguntas)
        except (RuntimeError, ValueError) as erro:
            raise SugestaoIAIndisponivel() from erro
