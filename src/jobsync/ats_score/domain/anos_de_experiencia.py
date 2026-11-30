"""Domain Service: anos de experiência em desenvolvimento, calculados pelas datas do currículo."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from jobsync.shared_kernel.domain.menciona_termo import contem_palavra, normalizar_para_comparacao
from jobsync.shared_kernel.domain.periodo import Periodo, PeriodoInvalido

_DATA = r"(?:(?:[^\W\d_]{3,}\.?\s+)?\d{4}|\d{2}/\d{4})"
_FIM = rf"(?:{_DATA}|atual(?:mente)?|presente|present|current)"
_INTERVALO = re.compile(rf"(?<!\w)({_DATA})\s*[-–—]\s*({_FIM})(?!\w)", re.IGNORECASE)

_CARGOS_DE_DESENVOLVIMENTO = (
    "software engineer",
    "software engineering",
    "software developer",
    "engenheiro de software",
    "engenheira de software",
    "desenvolvedor",
    "desenvolvedora",
    "developer",
    "programador",
    "programadora",
    "backend engineer",
    "frontend engineer",
    "full stack",
    "fullstack",
    "data engineer",
    "engenheiro de dados",
    "devops engineer",
    "analista de sistemas",
    "analista programador",
)
_CARGOS_QUE_NAO_CONTAM = ("suporte", "support", "help desk", "helpdesk", "atendimento", "tecnico", "technician")


@dataclass(frozen=True)
class AnosDeExperiencia:
    """`calculavel` é falso quando o texto não traz nenhum período em datas."""

    meses: int
    calculavel: bool

    @property
    def anos(self) -> float:
        return round(self.meses / 12, 1)

    def formatado(self) -> str:
        anos, meses = divmod(self.meses, 12)
        partes = []
        if anos:
            partes.append(f"{anos} {'ano' if anos == 1 else 'anos'}")
        if meses:
            partes.append(f"{meses} {'mês' if meses == 1 else 'meses'}")
        return " e ".join(partes) or "0 meses"


def _indice_do_mes(ano: int, mes: int) -> int:
    return ano * 12 + (mes - 1)


class CalculadorDeAnosDeExperiencia:
    """Soma, sem repetir meses, os períodos de cargos de desenvolvimento.

    O cargo é o texto da mesma linha do período, quando ele traz um cargo; senão, o da linha seguinte.
    Suporte técnico e formação não contam. Um período só com anos vai de janeiro a dezembro.
    """

    def calcular(self, texto: str, hoje: date) -> AnosDeExperiencia:
        linhas = texto.splitlines()
        calculavel = False
        intervalos: list[tuple[int, int]] = []
        limite = _indice_do_mes(hoje.year, hoje.month)
        for numero, linha in enumerate(linhas):
            periodo = self._ler_periodo(linha)
            if periodo is None:
                continue
            calculavel = True
            if not self._e_cargo_de_desenvolvimento(self._cargo(linhas, numero)):
                continue
            inicio, fim = self._meses_do_periodo(periodo, limite)
            if fim > inicio:
                intervalos.append((inicio, fim))
        return AnosDeExperiencia(meses=self._meses_sem_repeticao(intervalos), calculavel=calculavel)

    @staticmethod
    def _ler_periodo(linha: str) -> Periodo | None:
        for encontrado in _INTERVALO.finditer(linha):
            try:
                return Periodo.ler(f"{encontrado.group(1)} - {encontrado.group(2)}")
            except PeriodoInvalido:
                continue
        return None

    @staticmethod
    def _cargo(linhas: list[str], numero: int) -> str:
        mesma = _INTERVALO.sub(" ", linhas[numero])
        if CalculadorDeAnosDeExperiencia._tem_palavra_de_cargo(mesma):
            return mesma
        for seguinte in linhas[numero + 1 :]:
            if seguinte.strip():
                return seguinte
        return ""

    @staticmethod
    def _tem_palavra_de_cargo(texto: str) -> bool:
        normalizado = normalizar_para_comparacao(texto)
        return any(contem_palavra(normalizado, termo) for termo in (*_CARGOS_DE_DESENVOLVIMENTO, *_CARGOS_QUE_NAO_CONTAM))

    @staticmethod
    def _e_cargo_de_desenvolvimento(cargo: str) -> bool:
        normalizado = normalizar_para_comparacao(cargo)
        if any(contem_palavra(normalizado, termo) for termo in _CARGOS_QUE_NAO_CONTAM):
            return False
        return any(contem_palavra(normalizado, termo) for termo in _CARGOS_DE_DESENVOLVIMENTO)

    @staticmethod
    def _meses_do_periodo(periodo: Periodo, limite: int) -> tuple[int, int]:
        ano_inicio, mes_inicio = periodo.inicio
        inicio = _indice_do_mes(ano_inicio, mes_inicio or 1)
        if periodo.fim is None:
            return inicio, limite
        ano_fim, mes_fim = periodo.fim
        fim = _indice_do_mes(ano_fim, mes_fim or 12)
        return inicio, min(fim, limite)

    @staticmethod
    def _meses_sem_repeticao(intervalos: list[tuple[int, int]]) -> int:
        total = 0
        fim_anterior: int | None = None
        for inicio, fim in sorted(intervalos):
            if fim_anterior is None or inicio > fim_anterior:
                total += fim - inicio
                fim_anterior = fim
            elif fim > fim_anterior:
                total += fim - fim_anterior
                fim_anterior = fim
        return total
