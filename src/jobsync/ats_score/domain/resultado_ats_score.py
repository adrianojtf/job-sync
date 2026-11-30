"""Value object para o resultado do cálculo de ATS Score."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito
    from jobsync.vaga import RequisitoTecnico


@dataclass(frozen=True)
class ResultadoAtsScore:
    """Nota de aderência (0-100), requisitos explícitos não cobertos e a situação de cada requisito."""

    nota: int
    requisitos_faltantes: tuple[RequisitoTecnico, ...]
    avaliacoes: tuple[AvaliacaoRequisito, ...] = ()
