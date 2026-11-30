"""Value object para o resultado do cálculo de ATS Score."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito
    from jobsync.ats_score.domain.calculador_de_nota import AlertaAts, FaixaDaNota
    from jobsync.vaga import RequisitoTecnico


@dataclass(frozen=True)
class ResultadoAtsScore:
    """Nota de aderência (0-100), requisitos explícitos ausentes e a situação de cada requisito.

    `nota` é `None` quando a análise é inconclusiva (nenhum requisito avaliável): nesse caso não
    há número, para não sugerir uma aderência perfeita sem base.
    """

    nota: int | None
    requisitos_faltantes: tuple[RequisitoTecnico, ...]
    avaliacoes: tuple[AvaliacaoRequisito, ...] = ()
    faixa: FaixaDaNota | None = None
    inconclusiva: bool = False
    alertas: tuple[AlertaAts, ...] = ()
    anos_calculados: float | None = None
