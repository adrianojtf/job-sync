"""Situação de cada requisito da vaga em relação ao currículo."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from jobsync.vaga.domain.analise_vaga import RequisitoTecnico


class SituacaoRequisito(Enum):
    """Da cobertura mais forte para a mais fraca."""

    COBERTO_COM_EVIDENCIA = auto()
    APENAS_CITADO = auto()
    ADJACENTE = auto()
    PARCIAL = auto()
    INCERTO = auto()
    AUSENTE = auto()


@dataclass(frozen=True)
class AvaliacaoRequisito:
    """`via_grupo` indica que a cobertura veio de outra alternativa do mesmo grupo "ou".

    `motivo` explica por que um idioma ou uma versão não foi coberto (IDIOMA_ABAIXO_DO_NIVEL,
    IDIOMA_SEM_NIVEL_CEFR, VERSAO_NAO_CITADA); o calculador o transforma em alerta.
    """

    requisito: RequisitoTecnico
    situacao: SituacaoRequisito
    trecho_de_apoio: str | None = None
    via_grupo: bool = False
    motivo: str | None = None
