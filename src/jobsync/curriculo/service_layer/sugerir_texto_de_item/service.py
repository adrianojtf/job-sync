"""Caso de uso: melhorar, via IA, o texto de uma responsabilidade ou conquista que o candidato adiciona.

Parte do que o candidato escreveu (ou do requisito do ATS, no primeiro pedido) e nada é persistido. A
veracidade não depende do prompt: número que o candidato não informou faz a sugestão ser recusada.
"""
from __future__ import annotations

from time import perf_counter

from jobsync.curriculo.domain.elucidacao import numeros_do_texto
from jobsync.curriculo.domain.melhorador_de_item_port import MelhoradorDeItemPort
from jobsync.curriculo.domain.refino import SugestaoRefinada
from jobsync.curriculo.service_layer.sugerir_texto_de_item.dtos import SugerirTextoDeItemInputDto
from jobsync.curriculo.service_layer.sugerir_texto_de_item.validator import SugerirTextoDeItemInputValidator
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel
from jobsync.curriculo.service_layer.validacoes_sugestao import registrar_sugestao

_NUMERO_INVENTADO = "A IA propôs um número que você não informou. Peça outra sugestão ou escreva o número."


class SugerirTextoDeItem:
    def __init__(self, melhorador: MelhoradorDeItemPort) -> None:
        self._melhorador = melhorador

    def executar(self, input_dto: SugerirTextoDeItemInputDto) -> SugestaoRefinada[str]:
        SugerirTextoDeItemInputValidator.validar(input_dto)
        foco = input_dto.refino.foco(com_vaga=True)
        inicio = perf_counter()
        try:
            sugerido = self._melhorador.melhorar(
                input_dto.destino,
                input_dto.texto.strip(),
                input_dto.requisito,
                input_dto.experiencia,
                input_dto.contexto,
                input_dto.refino,
            ).strip()
        except (RuntimeError, ValueError) as erro:
            raise SugestaoIAIndisponivel() from erro
        if not numeros_do_texto(sugerido) <= self._numeros_permitidos(input_dto):
            raise ValueError(_NUMERO_INVENTADO)
        registrar_sugestao(
            "vaga", input_dto.destino.name, len(input_dto.texto), len(sugerido), inicio, input_dto.refino, foco
        )
        return SugestaoRefinada(sugerido, foco)

    @staticmethod
    def _numeros_permitidos(input_dto: SugerirTextoDeItemInputDto) -> set[str]:
        fontes = [input_dto.texto]
        experiencia = input_dto.experiencia
        if experiencia is not None:
            fontes += [
                experiencia.periodo,
                experiencia.contexto,
                *experiencia.conquistas,
                *experiencia.responsabilidades,
                *experiencia.skills,
            ]
        return {numero for fonte in fontes for numero in numeros_do_texto(fonte)}
