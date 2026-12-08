"""Domain Service: nota do ATS por barreira e ranking, com alertas fora da nota.

Os valores (pesos, coberturas, tetos e faixas) são iniciais e serão calibrados com a base de vagas
de referência (JOB-0048, task 9.0).
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum, auto

from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    TipoRequisitoTecnico,
)

_PESOS = {
    ImportanciaRequisito.OBRIGATORIO: 0.70,
    ImportanciaRequisito.ESPERADO: 0.20,
    ImportanciaRequisito.DESEJAVEL: 0.10,
}
_COBERTURA = {
    SituacaoRequisito.COBERTO_COM_EVIDENCIA: 1.0,
    SituacaoRequisito.APENAS_CITADO: 1.0,
    SituacaoRequisito.ADJACENTE: 0.7,
    SituacaoRequisito.PARCIAL: 0.5,
    SituacaoRequisito.INCERTO: 0.5,
    SituacaoRequisito.AUSENTE: 0.0,
}
_TETO_BARREIRA_AUSENTE = 49
_TETO_BARREIRA_INCERTA = 69
_TETO_OBRIGATORIO_AUSENTE = 69
_TETO_OBRIGATORIO_PARCIAL = 84
_FORA_DA_NOTA = (CategoriaRequisitoTecnico.IDIOMA, CategoriaRequisitoTecnico.SOFT_SKILL)
_MOTIVOS_COM_ALERTA_PROPRIO = ("IDIOMA_ABAIXO_DO_NIVEL", "IDIOMA_SEM_NIVEL_CEFR", "VERSAO_NAO_CITADA")
_NAO_COMPROVADAS = (SituacaoRequisito.INCERTO, SituacaoRequisito.AUSENTE)
_IMPORTANCIA_ORDEM = (
    ImportanciaRequisito.OBRIGATORIO,
    ImportanciaRequisito.ESPERADO,
    ImportanciaRequisito.DESEJAVEL,
)


class FaixaDaNota(Enum):
    ALTA = auto()
    MEDIA = auto()
    BAIXA = auto()
    MUITO_BAIXA = auto()

    @classmethod
    def da_nota(cls, nota: int) -> "FaixaDaNota":
        if nota >= 85:
            return cls.ALTA
        if nota >= 70:
            return cls.MEDIA
        if nota >= 50:
            return cls.BAIXA
        return cls.MUITO_BAIXA


@dataclass(frozen=True)
class AlertaAts:
    """Aviso fora da nota: idioma não comprovado ou abaixo do nível, versão não citada, soft skill sem evidência, anos não calculáveis."""

    tipo: str
    requisito: str = ""


@dataclass(frozen=True)
class ResultadoDaNota:
    nota: int | None
    faixa: FaixaDaNota | None
    inconclusiva: bool
    alertas: tuple[AlertaAts, ...] = field(default=())


@dataclass
class _Unidade:
    importancia: ImportanciaRequisito
    situacao: SituacaoRequisito


class CalculadorDeNota:
    def calcular(self, avaliacoes: Sequence[AvaliacaoRequisito]) -> ResultadoDaNota:
        alertas = self._alertas(avaliacoes)
        unidades = self._unidades(avaliacoes)
        if not unidades:
            return ResultadoDaNota(nota=None, faixa=None, inconclusiva=True, alertas=alertas)
        base = self._nota_base(unidades)
        nota = min(base, self._teto(avaliacoes, unidades))
        return ResultadoDaNota(nota=nota, faixa=FaixaDaNota.da_nota(nota), inconclusiva=False, alertas=alertas)

    @staticmethod
    def _alertas(avaliacoes: Sequence[AvaliacaoRequisito]) -> tuple[AlertaAts, ...]:
        alertas: list[AlertaAts] = []
        for avaliacao in avaliacoes:
            if avaliacao.motivo in _MOTIVOS_COM_ALERTA_PROPRIO:
                alertas.append(AlertaAts(avaliacao.motivo, avaliacao.requisito.nome))
                continue
            if avaliacao.situacao not in _NAO_COMPROVADAS:
                continue
            categoria = avaliacao.requisito.categoria
            if categoria == CategoriaRequisitoTecnico.IDIOMA:
                alertas.append(AlertaAts("IDIOMA_NAO_COMPROVADO", avaliacao.requisito.nome))
            elif categoria == CategoriaRequisitoTecnico.SOFT_SKILL:
                alertas.append(AlertaAts("SOFT_SKILL_SEM_EVIDENCIA", avaliacao.requisito.nome))
        return tuple(alertas)

    @staticmethod
    def _unidades(avaliacoes: Sequence[AvaliacaoRequisito]) -> list[_Unidade]:
        """Cada requisito é uma unidade; um grupo de alternativas é uma só, com a melhor situação."""
        unidades: dict[str, _Unidade] = {}
        for indice, avaliacao in enumerate(avaliacoes):
            requisito = avaliacao.requisito
            if (
                requisito.tipo != TipoRequisitoTecnico.EXPLICITO
                or requisito.categoria in _FORA_DA_NOTA
                or requisito.importancia == ImportanciaRequisito.CONTEXTO
            ):
                continue
            chave = f"grupo:{requisito.grupo}" if requisito.grupo else f"requisito:{indice}"
            atual = unidades.get(chave)
            if atual is None:
                unidades[chave] = _Unidade(requisito.importancia, avaliacao.situacao)
                continue
            if _IMPORTANCIA_ORDEM.index(requisito.importancia) < _IMPORTANCIA_ORDEM.index(atual.importancia):
                atual.importancia = requisito.importancia
            if _COBERTURA[avaliacao.situacao] > _COBERTURA[atual.situacao]:
                atual.situacao = avaliacao.situacao
        return list(unidades.values())

    @staticmethod
    def _nota_base(unidades: list[_Unidade]) -> int:
        """Pesos 70/20/10, renormalizados pelas classes que existem na vaga."""
        ponderado = 0.0
        peso_total = 0.0
        for importancia, peso in _PESOS.items():
            da_classe = [_COBERTURA[u.situacao] for u in unidades if u.importancia == importancia]
            if da_classe:
                ponderado += peso * sum(da_classe) / len(da_classe)
                peso_total += peso
        return round(100 * ponderado / peso_total)

    @staticmethod
    def _teto(avaliacoes: Sequence[AvaliacaoRequisito], unidades: list[_Unidade]) -> int:
        tetos = [100]
        for avaliacao in avaliacoes:
            if not avaliacao.requisito.barreira:
                continue
            if avaliacao.situacao == SituacaoRequisito.AUSENTE:
                tetos.append(_TETO_BARREIRA_AUSENTE)
            elif avaliacao.situacao in (SituacaoRequisito.INCERTO, SituacaoRequisito.PARCIAL, SituacaoRequisito.ADJACENTE):
                tetos.append(_TETO_BARREIRA_INCERTA)
        for unidade in unidades:
            if unidade.importancia != ImportanciaRequisito.OBRIGATORIO:
                continue
            if unidade.situacao == SituacaoRequisito.AUSENTE:
                tetos.append(_TETO_OBRIGATORIO_AUSENTE)
            elif unidade.situacao in (SituacaoRequisito.PARCIAL, SituacaoRequisito.INCERTO):
                tetos.append(_TETO_OBRIGATORIO_PARCIAL)
        return min(tetos)
