"""Conversão da análise de vaga de e para JSON (colunas JSONB).

Os campos acrescentados em JOB-0048 são opcionais na leitura: JSON gravado antes deles continua
legível e assume os valores padrão do domínio (importância esperada e incerta).
"""
from __future__ import annotations

from typing import Any

from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    ProfundidadeExigida,
    RequisitoTecnico,
    Senioridade,
    TipoRequisitoTecnico,
    VersaoExigida,
)


def _nome(valor: Any) -> str | None:
    return None if valor is None else valor.name


def _versao_para_json(versao: VersaoExigida | None) -> dict[str, Any] | None:
    if versao is None:
        return None
    return {"valor": versao.valor, "ou_superior": versao.ou_superior}


def _requisito_para_json(requisito: RequisitoTecnico) -> dict[str, Any]:
    return {
        "nome": requisito.nome,
        "categoria": requisito.categoria.name,
        "tipo": requisito.tipo.name,
        "origem": requisito.origem.name,
        "importancia": requisito.importancia.name,
        "importancia_incerta": requisito.importancia_incerta,
        "profundidade": _nome(requisito.profundidade),
        "anos_minimos": requisito.anos_minimos,
        "versao": _versao_para_json(requisito.versao),
        "grupo": requisito.grupo,
        "grupo_aberto": requisito.grupo_aberto,
        "trecho_origem": requisito.trecho_origem,
        "barreira": requisito.barreira,
        "descritivo": requisito.descritivo,
        "nivel_minimo": _nome(requisito.nivel_minimo),
    }


def analise_para_json(analise: AnaliseVaga) -> dict[str, Any]:
    return {
        "requisitos": [_requisito_para_json(requisito) for requisito in analise.requisitos],
        "ambiguidade": list(analise.ambiguidade),
        "texto_original": analise.texto_original,
        "senioridade": _nome(analise.senioridade),
    }


def _requisito_de_json(dados: dict[str, Any]) -> RequisitoTecnico:
    versao = dados.get("versao")
    profundidade = dados.get("profundidade")
    return RequisitoTecnico(
        nome=dados["nome"],
        categoria=CategoriaRequisitoTecnico[dados["categoria"]],
        tipo=TipoRequisitoTecnico[dados["tipo"]],
        origem=OrigemRequisitoTecnico[dados["origem"]],
        importancia=ImportanciaRequisito[dados.get("importancia", "ESPERADO")],
        importancia_incerta=dados.get("importancia_incerta", True),
        profundidade=ProfundidadeExigida[profundidade] if profundidade else None,
        anos_minimos=dados.get("anos_minimos"),
        versao=VersaoExigida(versao["valor"], versao.get("ou_superior", False)) if versao else None,
        grupo=dados.get("grupo"),
        grupo_aberto=dados.get("grupo_aberto", False),
        trecho_origem=dados.get("trecho_origem"),
        barreira=dados.get("barreira", False),
        descritivo=dados.get("descritivo", False),
        nivel_minimo=NivelCefr[dados["nivel_minimo"]] if dados.get("nivel_minimo") else None,
    )


def analise_de_json(conteudo: dict[str, Any]) -> AnaliseVaga:
    senioridade = conteudo.get("senioridade")
    return AnaliseVaga(
        requisitos=tuple(_requisito_de_json(requisito) for requisito in conteudo["requisitos"]),
        ambiguidade=tuple(conteudo["ambiguidade"]),
        texto_original=conteudo["texto_original"],
        senioridade=Senioridade[senioridade] if senioridade else None,
    )
