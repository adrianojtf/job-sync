"""Domain Service: calcula o ATS Score de um currículo adaptado em relação a uma vaga.

Lógica pura de domínio (sem porta/infraestrutura): compara os requisitos da vaga com o conteúdo do
currículo (casamento léxico, anos de experiência pelas datas) e calcula a nota por barreira e
ranking. Stateless, sem dependência de repositório ou serviço externo.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import date
from typing import Protocol

from jobsync.vaga import AnaliseVaga, CategoriaRequisitoTecnico, TipoRequisitoTecnico

from jobsync.ats_score.domain.anos_de_experiencia import CalculadorDeAnosDeExperiencia
from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.ats_score.domain.calculador_de_nota import AlertaAts, CalculadorDeNota
from jobsync.ats_score.domain.casamento_lexico import CasadorLexico
from jobsync.ats_score.domain.resultado_ats_score import ResultadoAtsScore

_COBERTAS = (SituacaoRequisito.COBERTO_COM_EVIDENCIA, SituacaoRequisito.APENAS_CITADO, SituacaoRequisito.ADJACENTE)


class _FonteDeConteudo(Protocol):
    """Contrato do objeto que fornece o conteúdo textual a ser avaliado."""

    @property
    def secoes(self) -> tuple[object, ...]:
        ...


class CalcularAtsScore:
    """Calcula a nota de aderência (0-100) e os requisitos explícitos ausentes."""

    def __init__(
        self,
        casador: CasadorLexico | None = None,
        calculador_de_nota: CalculadorDeNota | None = None,
        calculador_de_anos: CalculadorDeAnosDeExperiencia | None = None,
        hoje: Callable[[], date] = date.today,
    ) -> None:
        self._casador = casador or CasadorLexico()
        self._calculador_de_nota = calculador_de_nota or CalculadorDeNota()
        self._calculador_de_anos = calculador_de_anos or CalculadorDeAnosDeExperiencia()
        self._hoje = hoje

    def executar(self, fonte_conteudo: _FonteDeConteudo, analise_vaga: AnaliseVaga) -> ResultadoAtsScore:
        avaliaveis = [
            requisito
            for requisito in analise_vaga.requisitos
            if requisito.tipo == TipoRequisitoTecnico.EXPLICITO
            or requisito.categoria == CategoriaRequisitoTecnico.IDIOMA
        ]
        if not avaliaveis:
            return ResultadoAtsScore(nota=None, requisitos_faltantes=(), inconclusiva=True)

        conteudo_completo = "\n".join(secao.conteudo for secao in fonte_conteudo.secoes)
        avaliacoes = self._casador.avaliar(avaliaveis, conteudo_completo)
        avaliacoes, anos_calculados, alertas_de_anos = self._aplicar_anos(avaliacoes, conteudo_completo)
        nota = self._calculador_de_nota.calcular(avaliacoes)

        return ResultadoAtsScore(
            nota=nota.nota,
            requisitos_faltantes=tuple(
                avaliacao.requisito
                for avaliacao in avaliacoes
                if avaliacao.situacao == SituacaoRequisito.AUSENTE
            ),
            avaliacoes=avaliacoes,
            faixa=nota.faixa,
            inconclusiva=nota.inconclusiva,
            alertas=(*nota.alertas, *alertas_de_anos),
            anos_calculados=anos_calculados,
        )

    def _aplicar_anos(
        self, avaliacoes: tuple[AvaliacaoRequisito, ...], conteudo: str
    ) -> tuple[tuple[AvaliacaoRequisito, ...], float | None, tuple[AlertaAts, ...]]:
        """Anos abaixo do exigido dão cobertura parcial; sem períodos no texto, só um alerta."""
        if not any(avaliacao.requisito.anos_minimos for avaliacao in avaliacoes):
            return avaliacoes, None, ()
        anos = self._calculador_de_anos.calcular(conteudo, self._hoje())
        if not anos.calculavel:
            return avaliacoes, None, (AlertaAts("ANOS_NAO_CALCULAVEIS"),)
        ajustadas = tuple(
            replace(avaliacao, situacao=SituacaoRequisito.PARCIAL)
            if self._faltam_anos(avaliacao, anos.meses)
            else avaliacao
            for avaliacao in avaliacoes
        )
        return ajustadas, anos.anos, ()

    @staticmethod
    def _faltam_anos(avaliacao: AvaliacaoRequisito, meses: int) -> bool:
        exigidos = avaliacao.requisito.anos_minimos
        return bool(exigidos) and avaliacao.situacao in _COBERTAS and meses < exigidos * 12
