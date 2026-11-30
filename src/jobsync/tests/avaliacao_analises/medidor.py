"""Medidor das análises de vaga: roda a análise atual sobre um caso e compara com o gabarito."""
from __future__ import annotations

import time
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Protocol

from jobsync.tests.avaliacao_analises.gabarito import Gabarito
from jobsync.tests.avaliacao_analises.metricas import (
    CalculadorDeConcordancia,
    CalculadorDeConsistencia,
    CalculadorDeErrosDeCasamento,
    ErrosDeCasamento,
    ResultadoConcordancia,
    variacao_da_nota,
)


class FonteDeTextos(Protocol):
    def descricao_da_vaga(self, caso: str) -> str: ...

    def texto_do_curriculo(self, caso: str) -> str: ...


@dataclass(frozen=True)
class ResultadoDoCaso:
    caso: str
    status_anotacao: str
    entra_na_concordancia: bool
    nota_atual: int
    nota_nova: int | None
    variacao_da_nota: int | None
    requisitos_extraidos: int
    concordancia: ResultadoConcordancia
    erros: ErrosDeCasamento
    consistencia: float | None
    latencia_media_s: float


def _nome(valor: Any) -> str | None:
    if valor is None:
        return None
    return getattr(valor, "name", str(valor))


def _importancia_extraida(requisito: Any) -> str | None:
    if getattr(requisito, "importancia_incerta", False):
        return None
    return _nome(getattr(requisito, "importancia", None))


class Medidor:
    def __init__(self, analisador: Any, calculadora: Any, fonte: FonteDeTextos) -> None:
        self._analisador = analisador
        self._calculadora = calculadora
        self._fonte = fonte

    def medir(
        self, gabarito: Gabarito, execucoes: int = 1, medir_concordancia: bool = True
    ) -> ResultadoDoCaso:
        descricao = self._fonte.descricao_da_vaga(gabarito.caso)
        curriculo = SimpleNamespace(
            secoes=(SimpleNamespace(conteudo=self._fonte.texto_do_curriculo(gabarito.caso)),)
        )
        situacoes_por_execucao: list[dict[str, str]] = []
        importancias: dict[str, str | None] = {}
        nota_nova: int | None = None
        requisitos_extraidos = 0
        duracao_total = 0.0
        for _ in range(max(1, execucoes)):
            inicio = time.perf_counter()
            analise = self._analisador.analisar(descricao)
            resultado = self._calculadora.executar(curriculo, analise)
            duracao_total += time.perf_counter() - inicio
            situacoes_por_execucao.append(self._situacoes(analise, resultado))
            importancias = {r.nome: _importancia_extraida(r) for r in analise.requisitos}
            nota_nova = getattr(resultado, "nota", None)
            requisitos_extraidos = len(analise.requisitos)
        return ResultadoDoCaso(
            caso=gabarito.caso,
            status_anotacao=gabarito.status_anotacao,
            entra_na_concordancia=gabarito.entra_na_concordancia,
            nota_atual=gabarito.nota_atual,
            nota_nova=nota_nova,
            variacao_da_nota=variacao_da_nota(gabarito.nota_atual, nota_nova),
            requisitos_extraidos=requisitos_extraidos,
            concordancia=(
                CalculadorDeConcordancia().calcular(gabarito.requisitos, importancias)
                if medir_concordancia
                else ResultadoConcordancia(0, 0, ())
            ),
            erros=CalculadorDeErrosDeCasamento().calcular(gabarito.requisitos, situacoes_por_execucao[-1]),
            consistencia=CalculadorDeConsistencia().calcular(situacoes_por_execucao),
            latencia_media_s=round(duracao_total / max(1, execucoes), 3),
        )

    def medir_todos(self, gabaritos: tuple[Gabarito, ...], execucoes: int = 1) -> tuple[ResultadoDoCaso, ...]:
        return tuple(self.medir(gabarito, execucoes) for gabarito in gabaritos)

    @staticmethod
    def _situacoes(analise: Any, resultado: Any) -> dict[str, str]:
        avaliacoes = getattr(resultado, "avaliacoes", None)
        if avaliacoes:
            return {avaliacao.requisito.nome: avaliacao.situacao.name for avaliacao in avaliacoes}
        faltantes = {requisito.nome for requisito in resultado.requisitos_faltantes}
        return {
            requisito.nome: "AUSENTE" if requisito.nome in faltantes else "COBERTO_COM_EVIDENCIA"
            for requisito in analise.requisitos
        }
