"""Leitura de números em variáveis de ambiente, com erro claro quando o valor é inválido."""
from __future__ import annotations

import math
from collections.abc import Mapping


def ler_inteiro(ambiente: Mapping[str, str], nome: str, *, padrao: int, minimo: int = 1) -> int:
    """Lê um inteiro `>= minimo`. Variável ausente ou em branco devolve o padrão."""
    texto = (ambiente.get(nome) or "").strip()
    if not texto:
        return padrao
    try:
        numero = int(texto)
    except ValueError:
        raise ValueError(f"{nome} deve ser um número inteiro maior ou igual a {minimo}.") from None
    if numero < minimo:
        raise ValueError(f"{nome} deve ser um número inteiro maior ou igual a {minimo}.")
    return numero


def ler_decimal_positivo(ambiente: Mapping[str, str], nome: str, *, padrao: float) -> float:
    """Lê um número finito maior que zero. Variável ausente ou em branco devolve o padrão."""
    texto = (ambiente.get(nome) or "").strip()
    if not texto:
        return padrao
    try:
        numero = float(texto)
    except ValueError:
        raise ValueError(f"{nome} deve ser um número maior que zero.") from None
    if not math.isfinite(numero) or numero <= 0:
        raise ValueError(f"{nome} deve ser um número maior que zero.")
    return numero
