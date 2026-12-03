"""Gabaritos da avaliação de coerência do currículo adaptado (JOB-0052).

Cada caso traz um perfil, uma vaga e as seções de um rascunho, com o que se espera de cada seção:
`ok` (coerente) ou `sinalizar` (a avaliação deve pedir atenção). Os textos são fictícios.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from jobsync.curriculo.domain.avaliacao_coerencia import TipoSecaoAvaliada

DIRETORIO_PADRAO = Path(__file__).parent / "gabaritos_coerencia"
_ESPERADOS = {"ok": False, "sinalizar": True}


@dataclass(frozen=True)
class SecaoEsperada:
    tipo: TipoSecaoAvaliada
    rotulo: str
    texto: str
    sinalizar: bool


@dataclass(frozen=True)
class CasoDeCoerencia:
    id: str
    descricao: str
    base_do_perfil: str
    descricao_vaga: str
    secoes: tuple[SecaoEsperada, ...]


def carregar_casos_de_coerencia(diretorio: Path = DIRETORIO_PADRAO) -> list[CasoDeCoerencia]:
    return [_caso(json.loads(arquivo.read_text(encoding="utf-8"))) for arquivo in sorted(diretorio.glob("caso-*.json"))]


def _caso(dados: dict) -> CasoDeCoerencia:
    secoes = tuple(_secao(secao) for secao in dados.get("secoes", []))
    if not secoes:
        raise ValueError(f"O caso {dados.get('id')} precisa de ao menos uma seção.")
    return CasoDeCoerencia(
        id=dados["id"],
        descricao=dados["descricao"],
        base_do_perfil=dados["base_do_perfil"],
        descricao_vaga=dados["descricao_vaga"],
        secoes=secoes,
    )


def _secao(dados: dict) -> SecaoEsperada:
    esperado = dados.get("esperado")
    if esperado not in _ESPERADOS:
        raise ValueError(f"O campo esperado deve ser 'ok' ou 'sinalizar', não {esperado!r}.")
    try:
        tipo = TipoSecaoAvaliada(dados.get("tipo"))
    except ValueError as erro:
        raise ValueError(f"O tipo de seção {dados.get('tipo')!r} é desconhecido.") from erro
    return SecaoEsperada(tipo=tipo, rotulo=dados["rotulo"], texto=dados["texto"], sinalizar=_ESPERADOS[esperado])
