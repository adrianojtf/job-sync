"""Fonte local dos textos da medição: vagas no banco do autor e currículo em arquivo."""
from __future__ import annotations

import json
import os
from pathlib import Path

import psycopg

CAMINHO_DO_MAPA_LOCAL = Path(__file__).parent / "mapa-local.json"


class FonteLocal:
    """Lê `mapa-local.json` (ignorado pelo Git): para cada caso, o id da vaga e o arquivo do currículo."""

    def __init__(self, mapa: dict[str, dict[str, str]], url_do_banco: str) -> None:
        self._mapa = mapa
        self._url_do_banco = url_do_banco

    @classmethod
    def a_partir_do_ambiente(cls, caminho: Path = CAMINHO_DO_MAPA_LOCAL) -> "FonteLocal":
        url = os.getenv("DATABASE_URL")
        if not url:
            raise ValueError("Defina DATABASE_URL para ler as vagas.")
        mapa = json.loads(Path(caminho).read_text(encoding="utf-8"))
        return cls(mapa, url)

    def descricao_da_vaga(self, caso: str) -> str:
        with psycopg.connect(self._url_do_banco) as conexao:
            linha = conexao.execute(
                "SELECT texto_descricao FROM vaga WHERE id = %s", (self._mapa[caso]["vaga_id"],)
            ).fetchone()
        if linha is None:
            raise LookupError(f"A vaga do caso {caso} não está no banco.")
        return linha[0]

    def texto_do_curriculo(self, caso: str) -> str:
        return Path(self._mapa[caso]["curriculo"]).read_text(encoding="utf-8")
