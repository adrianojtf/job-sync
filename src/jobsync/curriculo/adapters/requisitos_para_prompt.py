"""Formatação única dos requisitos da vaga para os prompts de geração do currículo (JOB-0048)."""
from __future__ import annotations

from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    ImportanciaRequisito,
    ProfundidadeExigida,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)

_BLOCOS = (
    (ImportanciaRequisito.OBRIGATORIO, "Obrigatórios"),
    (ImportanciaRequisito.ESPERADO, "Esperados"),
    (ImportanciaRequisito.DESEJAVEL, "Desejáveis"),
    (ImportanciaRequisito.CONTEXTO, "Contexto (não vira conteúdo do currículo)"),
)
_PROFUNDIDADES = {
    ProfundidadeExigida.NOCOES: "noções",
    ProfundidadeExigida.BASICO: "básico",
    ProfundidadeExigida.SOLIDO: "sólido",
    ProfundidadeExigida.AVANCADO: "avançado",
}


def descrever_requisitos(analise: AnaliseVaga) -> str:
    """Blocos por importância quando a análise a conhece; senão, a lista por tipo de sempre."""
    if any(not requisito.importancia_incerta for requisito in analise.requisitos):
        return _por_importancia(analise)
    return _por_tipo(analise)


def versoes_a_confirmar(analise: AnaliseVaga) -> str:
    """Tecnologias com versão exigida; só entram no currículo se o candidato confirmar o uso."""
    versoes = [
        f"{requisito.nome} {_texto_da_versao(requisito)}"
        for requisito in analise.requisitos
        if requisito.versao is not None
    ]
    return ", ".join(versoes)


def _por_tipo(analise: AnaliseVaga) -> str:
    def nomes(tipo: TipoRequisitoTecnico) -> str:
        return ", ".join(r.nome for r in analise.requisitos if r.tipo == tipo) or "nenhum"

    return (
        f"Requisitos explícitos da vaga: {nomes(TipoRequisitoTecnico.EXPLICITO)}\n"
        f"Requisitos implícitos da vaga: {nomes(TipoRequisitoTecnico.IMPLICITO)}"
    )


def _por_importancia(analise: AnaliseVaga) -> str:
    linhas = []
    for importancia, rotulo in _BLOCOS:
        requisitos = [r for r in analise.requisitos if r.importancia == importancia]
        if requisitos:
            linhas.append(f"{rotulo}: {_itens(requisitos)}")
    return "\n".join(linhas)


def _itens(requisitos: list[RequisitoTecnico]) -> str:
    itens: list[str] = []
    grupos_ja_descritos: set[str] = set()
    for requisito in requisitos:
        if requisito.grupo is None:
            itens.append(_com_detalhes(requisito))
        elif requisito.grupo not in grupos_ja_descritos:
            grupos_ja_descritos.add(requisito.grupo)
            membros = [_com_detalhes(r) for r in requisitos if r.grupo == requisito.grupo]
            itens.append(f"qualquer um de: {', '.join(membros)}")
    return "; ".join(itens)


def _com_detalhes(requisito: RequisitoTecnico) -> str:
    detalhes = []
    if requisito.profundidade is not None:
        detalhes.append(f"profundidade: {_PROFUNDIDADES[requisito.profundidade]}")
    if requisito.versao is not None:
        detalhes.append(f"versão: {_texto_da_versao(requisito)}")
    return f"{requisito.nome} ({'; '.join(detalhes)})" if detalhes else requisito.nome


def _texto_da_versao(requisito: RequisitoTecnico) -> str:
    assert requisito.versao is not None
    sufixo = " ou superior" if requisito.versao.ou_superior else ""
    return f"{requisito.versao.valor}{sufixo}"
