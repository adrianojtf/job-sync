"""Leitura de vagas do Zoho Recruit, que embute os dados da vaga na página em `var jobs = JSON.parse('...')`."""
from __future__ import annotations

import json
import re
from typing import Any, Optional
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from jobsync.vaga.adapters.html_para_texto import converter_html_em_texto
from jobsync.vaga.domain.dados_vaga import DadosVaga

_PADRAO_JOBS = re.compile(r"var\s+jobs\s*=\s*JSON\.parse\('((?:[^'\\]|\\.)*)'\)", re.DOTALL)
_PADRAO_ESCAPE_JS = re.compile(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|.)", re.DOTALL)
_PADRAO_ID_NO_CAMINHO = re.compile(r"/(\d{6,})(?:/|$)")
_ESCAPES_SIMPLES = {"n": "\n", "t": "\t", "r": "\r"}


def extrair_dados_zoho_recruit(pagina_html: str, url: Optional[str]) -> Optional[DadosVaga]:
    """Devolve os dados da vaga embutida na página do Zoho Recruit, ou `None` se não houver uma utilizável."""
    vagas = _ler_vagas_embutidas(pagina_html)
    vaga = _escolher_vaga(vagas, url)
    if vaga is None:
        return None
    descricao = converter_html_em_texto(_texto(vaga.get("Job_Description")) or "")
    if not descricao:
        return None
    try:
        return DadosVaga(
            descricao=descricao,
            cargo=_texto(vaga.get("Posting_Title")) or _texto(vaga.get("Job_Opening_Name")),
            empresa=_nome_da_empresa(pagina_html),
            local=_local(vaga),
            url=url,
            tipo_contratacao=_texto(vaga.get("Job_Type")),
            setor=_texto(vaga.get("Industry")),
        )
    except ValueError:
        return None


def _ler_vagas_embutidas(pagina_html: str) -> list[dict]:
    correspondencia = _PADRAO_JOBS.search(pagina_html)
    if correspondencia is None:
        return []
    try:
        conteudo = json.loads(_desescapar_literal_js(correspondencia.group(1)))
    except ValueError:
        return []
    if not isinstance(conteudo, list):
        return []
    return [item for item in conteudo if isinstance(item, dict)]


def _desescapar_literal_js(literal: str) -> str:
    """Desfaz os escapes de um literal de texto JavaScript (`\\x22`, `\\u2013`, `\\/`, `\\-`, `\\\\`)."""

    def trocar(correspondencia: re.Match) -> str:
        escape = correspondencia.group(1)
        if escape[0] in "xu" and len(escape) > 1:
            return chr(int(escape[1:], 16))
        return _ESCAPES_SIMPLES.get(escape, escape)

    return _PADRAO_ESCAPE_JS.sub(trocar, literal)


def _escolher_vaga(vagas: list[dict], url: Optional[str]) -> Optional[dict]:
    id_no_link = _id_no_link(url)
    if id_no_link is not None:
        for vaga in vagas:
            if vaga.get("id") == id_no_link:
                return vaga
    return vagas[0] if len(vagas) == 1 else None


def _id_no_link(url: Optional[str]) -> Optional[str]:
    if not url:
        return None
    correspondencia = _PADRAO_ID_NO_CAMINHO.search(urlsplit(url).path)
    return correspondencia.group(1) if correspondencia else None


def _nome_da_empresa(pagina_html: str) -> Optional[str]:
    meta = BeautifulSoup(pagina_html, "html.parser").find("meta", attrs={"property": "og:site_name"})
    return _texto(meta.get("content")) if meta else None


def _local(vaga: dict) -> Optional[str]:
    partes = [_texto(vaga.get(campo)) for campo in ("City", "State", "Country")]
    local = ", ".join(parte for parte in partes if parte)
    if local:
        return local
    return "Remoto" if vaga.get("Remote_Job") is True else None


def _texto(valor: Any) -> Optional[str]:
    return valor if isinstance(valor, str) and valor.strip() else None
