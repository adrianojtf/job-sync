"""Gabaritos da base de referência das análises de vaga (JOB-0048)."""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DIRETORIO_PADRAO = Path(__file__).parent / "gabaritos"

IMPORTANCIAS = ("OBRIGATORIO", "ESPERADO", "DESEJAVEL", "CONTEXTO")
SITUACOES = (
    "COBERTO_COM_EVIDENCIA",
    "APENAS_CITADO",
    "ADJACENTE",
    "PARCIAL",
    "INCERTO",
    "AUSENTE",
)
STATUS_DA_ANOTACAO = ("aceita_pelo_autor", "independente", "parcial", "delegada")
STATUS_QUE_ENTRAM_NA_CONCORDANCIA = ("independente",)


@dataclass(frozen=True)
class RequisitoEsperado:
    nome: str
    importancia: str
    situacao_no_curriculo_base: str | None = None
    profundidade: str | None = None
    anos_minimos: int | None = None
    grupo: str | None = None
    categoria: str | None = None
    confirmado: bool = True
    versao: str | None = None
    versao_ou_superior: bool = False
    barreira: bool = False
    grupo_aberto: bool = False
    descritivo: bool = False
    tipo: str | None = None

    def __post_init__(self) -> None:
        if not self.nome or not self.nome.strip():
            raise ValueError("O nome do requisito esperado não pode ser vazio.")
        if self.importancia not in IMPORTANCIAS:
            raise ValueError(f"Importância inválida para '{self.nome}': {self.importancia}.")
        if self.situacao_no_curriculo_base is not None and self.situacao_no_curriculo_base not in SITUACOES:
            raise ValueError(
                f"Situação inválida para '{self.nome}': {self.situacao_no_curriculo_base}."
            )


@dataclass(frozen=True)
class Gabarito:
    caso: str
    idioma: str
    status_anotacao: str
    nota_atual: int
    requisitos: tuple[RequisitoEsperado, ...]
    senioridade: str | None = None
    sinais_de_alerta: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.caso or not self.caso.strip():
            raise ValueError("O identificador do caso não pode ser vazio.")
        if self.status_anotacao not in STATUS_DA_ANOTACAO:
            raise ValueError(f"Status de anotação inválido no caso {self.caso}: {self.status_anotacao}.")
        if not self.requisitos:
            raise ValueError(f"O caso {self.caso} não tem requisitos.")

    @property
    def entra_na_concordancia(self) -> bool:
        return self.status_anotacao in STATUS_QUE_ENTRAM_NA_CONCORDANCIA


_CAMPOS_DO_REQUISITO = (
    "situacao_no_curriculo_base",
    "profundidade",
    "anos_minimos",
    "grupo",
    "categoria",
    "confirmado",
    "versao",
    "versao_ou_superior",
    "barreira",
    "grupo_aberto",
    "descritivo",
    "tipo",
)


def _requisito_de_json(dados: Mapping[str, Any]) -> RequisitoEsperado:
    opcionais = {campo: dados[campo] for campo in _CAMPOS_DO_REQUISITO if campo in dados}
    return RequisitoEsperado(nome=dados["nome"], importancia=dados["importancia"], **opcionais)


def carregar_gabarito(caminho: Path) -> Gabarito:
    dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    return Gabarito(
        caso=dados["caso"],
        idioma=dados["idioma"],
        status_anotacao=dados["status_anotacao"],
        nota_atual=dados["nota_atual"],
        senioridade=dados.get("senioridade"),
        sinais_de_alerta=tuple(dados.get("sinais_de_alerta", ())),
        requisitos=tuple(_requisito_de_json(item) for item in dados["requisitos"]),
    )


def carregar_gabaritos(diretorio: Path = DIRETORIO_PADRAO) -> tuple[Gabarito, ...]:
    return tuple(carregar_gabarito(caminho) for caminho in sorted(Path(diretorio).glob("caso-*.json")))
