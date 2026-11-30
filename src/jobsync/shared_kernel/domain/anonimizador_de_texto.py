"""Domain Service: tira dados pessoais de um texto antes de enviá-lo a um provedor externo de IA."""
from __future__ import annotations

import re
from collections.abc import Sequence

REMOVIDO = "[removido]"

_PARTICULAS = frozenset({"de", "da", "do", "dos", "das", "di", "del", "van", "von", "e"})
_MINIMO_DE_LETRAS_DO_NOME = 3

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(
    r"(?:https?://|www\.)\S+"
    r"|(?:linkedin|github|gitlab|twitter|instagram|facebook)\.com/\S+",
    re.IGNORECASE,
)
_TELEFONE = re.compile(r"(?<![\w/])(?:\+|\()?\d[\d\s().-]{7,}\d(?!\w)")
_INTERVALO_DE_ANOS = re.compile(r"(?:19|20)\d{2}\s*[-.]?\s*(?:19|20)\d{2}")
_DATA_ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
_PONTUACAO_FINAL = ".,;:)]}'\""

_VARIANTES = {
    "a": "aàáâãäå",
    "e": "eèéêë",
    "i": "iìíîï",
    "o": "oòóôõö",
    "u": "uùúûü",
    "c": "cç",
    "n": "nñ",
}


def _padrao_sem_acento(termo: str) -> str:
    partes = []
    for caractere in termo.casefold():
        variantes = _VARIANTES.get(caractere)
        partes.append(f"[{variantes}]" if variantes else re.escape(caractere))
    return "".join(partes)


def _e_telefone(candidato: str) -> bool:
    if _INTERVALO_DE_ANOS.fullmatch(candidato.strip()) or _DATA_ISO.fullmatch(candidato.strip()):
        return False
    return 8 <= sum(caractere.isdigit() for caractere in candidato) <= 15


class AnonimizadorDeTexto:
    """Remove e-mail, telefone, links, perfis sociais e os termos pessoais informados (nome do candidato).

    Preserva números do currículo (volumes, percentuais, versões) e períodos como "2020 - 2022".
    """

    def __init__(self, termos_pessoais: Sequence[str] = ()) -> None:
        termos = sorted({t.strip() for t in termos_pessoais if t and t.strip()}, key=len, reverse=True)
        self._padroes_de_termos = [
            re.compile(rf"(?<!\w){_padrao_sem_acento(termo)}(?!\w)", re.IGNORECASE) for termo in termos
        ]

    @classmethod
    def para_nome(cls, nome_completo: str, *outros_termos: str) -> "AnonimizadorDeTexto":
        """Remove o nome completo e cada parte dele (sem partículas como "de" e "da")."""
        partes = [
            parte
            for parte in (nome_completo or "").split()
            if len(parte) >= _MINIMO_DE_LETRAS_DO_NOME and parte.casefold() not in _PARTICULAS
        ]
        return cls([nome_completo or "", *partes, *outros_termos])

    def anonimizar(self, texto: str) -> str:
        resultado = texto
        for padrao in self._padroes_de_termos:
            resultado = padrao.sub(REMOVIDO, resultado)
        resultado = _EMAIL.sub(REMOVIDO, resultado)
        resultado = _URL.sub(self._remover_url, resultado)
        return _TELEFONE.sub(lambda m: REMOVIDO if _e_telefone(m.group(0)) else m.group(0), resultado)

    @staticmethod
    def _remover_url(encontrado: re.Match[str]) -> str:
        url = encontrado.group(0)
        corpo = url.rstrip(_PONTUACAO_FINAL)
        return REMOVIDO + url[len(corpo) :]
