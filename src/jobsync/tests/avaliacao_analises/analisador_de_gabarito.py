"""Analisador determinístico da medição: reconstrói a análise de vaga a partir do gabarito.

Serve para medir só o que é determinístico (casamento, anos e nota) sem chamar o GPT nem o Jev. A
importância vem do gabarito, então a concordância de importância não é medida nesse modo.
"""
from __future__ import annotations

from collections.abc import Iterable

from jobsync.tests.avaliacao_analises.gabarito import Gabarito, RequisitoEsperado
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    ProfundidadeExigida,
    RequisitoTecnico,
    Senioridade,
    TipoRequisitoTecnico,
    VersaoExigida,
)


def _requisito(esperado: RequisitoEsperado) -> RequisitoTecnico:
    versao = VersaoExigida(esperado.versao, esperado.versao_ou_superior) if esperado.versao else None
    return RequisitoTecnico(
        nome=esperado.nome,
        categoria=CategoriaRequisitoTecnico[esperado.categoria or "TECNOLOGIA"],
        tipo=TipoRequisitoTecnico[esperado.tipo or "EXPLICITO"],
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        importancia=ImportanciaRequisito[esperado.importancia],
        importancia_incerta=False,
        profundidade=ProfundidadeExigida[esperado.profundidade] if esperado.profundidade else None,
        anos_minimos=esperado.anos_minimos,
        versao=versao,
        grupo=esperado.grupo,
        grupo_aberto=esperado.grupo_aberto,
        barreira=esperado.barreira,
        descritivo=esperado.descritivo,
    )


class AnalisadorDeGabarito:
    """A "descrição" recebida é o identificador do caso."""

    def __init__(self, gabaritos: Iterable[Gabarito]) -> None:
        self._por_caso = {gabarito.caso: gabarito for gabarito in gabaritos}

    def analisar(self, descricao_vaga: str) -> AnaliseVaga:
        gabarito = self._por_caso[descricao_vaga]
        return AnaliseVaga(
            requisitos=tuple(_requisito(esperado) for esperado in gabarito.requisitos),
            ambiguidade=(),
            texto_original=gabarito.caso,
            senioridade=Senioridade[gabarito.senioridade] if gabarito.senioridade else None,
        )
