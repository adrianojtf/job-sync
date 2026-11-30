"""Comparação de termos em textos: palavra inteira, sem diferenciar caixa nem acentos."""
from __future__ import annotations

import re
import unicodedata


def normalizar_para_comparacao(texto: str) -> str:
    """Minúsculas, sem acentos e sem espaços nas pontas, mantendo a pontuação ("C#", "CI/CD" continuam distintos)."""
    sem_acentos = "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", texto or "")
        if not unicodedata.combining(caractere)
    )
    return sem_acentos.casefold().strip()


def menciona_tecnologia(texto: str, tecnologia: str) -> bool:
    """Indica se o texto cita a tecnologia como palavra inteira, sem diferenciar maiúsculas.

    "Java" não casa com "JavaScript"; nomes com símbolos (".NET", "C#", "Node.js") são aceitos.
    """
    padrao = rf"(?<!\w){re.escape(tecnologia)}(?!\w)"
    return re.search(padrao, texto, flags=re.IGNORECASE) is not None


def contem_palavra(texto_normalizado: str, termo_normalizado: str) -> bool:
    """Como `menciona_tecnologia`, para textos e termos já normalizados."""
    if not termo_normalizado:
        return False
    padrao = rf"(?<!\w){re.escape(termo_normalizado)}(?!\w)"
    return re.search(padrao, texto_normalizado) is not None


def menciona_termo(texto: str, termo: str) -> bool:
    """Palavra inteira, ignorando caixa e acentos: "orientação" casa com "orientacao"."""
    return contem_palavra(normalizar_para_comparacao(texto), normalizar_para_comparacao(termo))
