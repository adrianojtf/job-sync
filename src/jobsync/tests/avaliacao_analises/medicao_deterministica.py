"""Medição determinística: casamento, anos e nota sobre o currículo-base, sem GPT nem Jev."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from jobsync.ats_score.domain.calcular_ats_score_service import CalcularAtsScore
from jobsync.tests.avaliacao_analises.analisador_de_gabarito import AnalisadorDeGabarito
from jobsync.tests.avaliacao_analises.gabarito import Gabarito
from jobsync.tests.avaliacao_analises.medidor import Medidor, ResultadoDoCaso


class FonteFixa:
    """O currículo é o mesmo em todos os casos; a "descrição" é o identificador do caso."""

    def __init__(self, texto_do_curriculo: str) -> None:
        self._texto_do_curriculo = texto_do_curriculo

    def descricao_da_vaga(self, caso: str) -> str:
        return caso

    def texto_do_curriculo(self, caso: str) -> str:
        return self._texto_do_curriculo


def medir_deterministico(
    gabaritos: Sequence[Gabarito], texto_do_curriculo: str, hoje: date
) -> tuple[ResultadoDoCaso, ...]:
    """Sem avaliador de evidência: requisitos descritivos ficam incertos, como sem o Jev."""
    medidor = Medidor(
        AnalisadorDeGabarito(gabaritos),
        CalcularAtsScore(hoje=lambda: hoje),
        FonteFixa(texto_do_curriculo),
    )
    return tuple(medidor.medir(gabarito, medir_concordancia=False) for gabarito in gabaritos)
