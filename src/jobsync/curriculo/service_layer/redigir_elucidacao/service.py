"""Caso de uso: redigir os itens que nascem das respostas a um achado do ATS (JOB-0049).

Nada é persistido: o candidato revisa e só o que ele aprova entra no currículo. A veracidade não
depende do prompt: item com número que o candidato não informou é descartado aqui.
"""
from __future__ import annotations

import logging
from dataclasses import replace

from jobsync.curriculo.domain.elucidacao import (
    ItemElucidado,
    ancorar_substituicoes,
    itens_novos,
    separar_itens_com_numero_inventado,
)
from jobsync.curriculo.domain.elucidacao_ports import RedatorDeElucidacaoPort
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.service_layer.redigir_elucidacao.dtos import RedigirElucidacaoInputDto
from jobsync.curriculo.service_layer.redigir_elucidacao.validator import RedigirElucidacaoInputValidator
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel

logger = logging.getLogger(__name__)


def _textos_da_experiencia(experiencia: ExperienciaAdaptada | None) -> tuple[str, ...]:
    if experiencia is None:
        return ()
    return (
        experiencia.periodo,
        experiencia.contexto,
        *experiencia.conquistas,
        *experiencia.responsabilidades,
        *experiencia.skills,
    )


class RedigirElucidacao:
    def __init__(self, redator: RedatorDeElucidacaoPort) -> None:
        self._redator = redator

    def executar(self, input_dto: RedigirElucidacaoInputDto) -> tuple[ItemElucidado, ...]:
        RedigirElucidacaoInputValidator.validar(input_dto)
        respostas = tuple(resposta for resposta in input_dto.respostas if resposta.resposta)
        entrada = replace(input_dto, respostas=respostas)
        try:
            itens = self._redator.redigir(entrada.achado, entrada.experiencia, respostas, entrada.contexto)
        except (RuntimeError, ValueError) as erro:
            raise SugestaoIAIndisponivel() from erro

        fontes = (*(resposta.resposta for resposta in respostas), *_textos_da_experiencia(entrada.experiencia))
        aceitos, descartados = separar_itens_com_numero_inventado(itens, fontes)
        skills = entrada.experiencia.skills if entrada.experiencia else ()
        experiencia = entrada.experiencia
        responsabilidades = experiencia.responsabilidades if experiencia else ()
        conquistas = experiencia.conquistas if experiencia else ()
        resultado = itens_novos(ancorar_substituicoes(aceitos, responsabilidades, conquistas), skills)
        nivel = logging.WARNING if descartados else logging.INFO
        logger.log(nivel, "Elucidação redigida (itens=%d, descartados=%d).", len(resultado), len(descartados))
        return resultado
