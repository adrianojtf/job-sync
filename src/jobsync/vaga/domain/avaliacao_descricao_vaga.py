"""Resultado de domínio para avaliação estruturada de uma descrição de vaga."""
from __future__ import annotations

import math
from dataclasses import dataclass

from jobsync.shared_kernel.domain.score_avaliacao import (
    ResultadoDimensaoAvaliacao,
    calcular_score_geral,
    calcular_score_ponderado,
)

PESO_DA_COMPLETUDE = 0.30
PESO_DA_CLAREZA = 0.25
PESO_DA_RELEVANCIA = 0.25
PESO_DA_INCLUSAO = 0.10
PESO_DOS_SINAIS_DE_ALERTA = 0.10
"""Pesos iniciais do score geral, a calibrar com a base de vagas de referência (JOB-0048)."""


@dataclass(frozen=True)
class InformacaoDoAnuncio:
    """Se o anúncio informa um item (senioridade, modalidade, tipo de contrato) e com que certeza."""

    informada: bool
    certeza: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.certeza) or not 0 <= self.certeza <= 1:
            raise ValueError("A certeza da informação deve estar entre 0 e 1.")


@dataclass(frozen=True)
class InformacoesDoAnuncio:
    """Salário e benefícios não entram: ficam fora da análise por decisão do produto."""

    senioridade: InformacaoDoAnuncio
    modalidade: InformacaoDoAnuncio
    tipo_de_contrato: InformacaoDoAnuncio


@dataclass(frozen=True)
class AvaliacaoDescricaoVaga:
    """As quatro dimensões originais, mais, opcionalmente, os sinais de alerta e as informações do anúncio.

    As rubricas são positivas: nota baixa em `exigencias_proporcionais` ou `descricao_especifica`
    é o sinal de alerta (exigência desproporcional, descrição genérica).
    """

    completude: ResultadoDimensaoAvaliacao
    clareza: ResultadoDimensaoAvaliacao
    relevancia: ResultadoDimensaoAvaliacao
    inclusao: ResultadoDimensaoAvaliacao
    exigencias_proporcionais: ResultadoDimensaoAvaliacao | None = None
    descricao_especifica: ResultadoDimensaoAvaliacao | None = None
    informacoes: InformacoesDoAnuncio | None = None

    @property
    def score(self) -> int:
        if self.exigencias_proporcionais is None or self.descricao_especifica is None:
            return calcular_score_geral(
                (self.completude, self.clareza, self.relevancia, self.inclusao)
            )
        peso_de_cada_sinal = PESO_DOS_SINAIS_DE_ALERTA / 2
        return calcular_score_ponderado(
            (
                (self.completude, PESO_DA_COMPLETUDE),
                (self.clareza, PESO_DA_CLAREZA),
                (self.relevancia, PESO_DA_RELEVANCIA),
                (self.inclusao, PESO_DA_INCLUSAO),
                (self.exigencias_proporcionais, peso_de_cada_sinal),
                (self.descricao_especifica, peso_de_cada_sinal),
            )
        )
