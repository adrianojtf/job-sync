"""Trechos de prompt compartilhados pelos adapters da elucidação guiada por ATS (JOB-0049)."""
from __future__ import annotations

from jobsync.curriculo.adapters.anonimizacao_do_contexto import anonimizar_para_envio
from jobsync.curriculo.adapters.prompt_contexto_vaga import linha_cargo_alvo
from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada

NOME_IDIOMA = {
    "pt": "português do Brasil",
    "en": "inglês (formato americano de currículo)",
}


def bloco_do_achado(achado: AchadoAts) -> str:
    situacao = "lacuna real (sem evidência no currículo)" if achado.lacuna_real else "ajuste de redação"
    return (
        f"Requisito do ATS: {achado.requisito}\n"
        f"Situação: {situacao}\n"
        f"Destino sugerido: {achado.destino.name}\n"
        f"Tipo de evidência: {achado.tipo_evidencia.name}\n\n"
    )


def bloco_da_experiencia(experiencia: ExperienciaAdaptada | None, contexto: ContextoVaga) -> str:
    if experiencia is None:
        return "Experiência: sem experiência escolhida (item do resumo ou das tecnologias).\n\n"
    linhas = [f"Experiência: {experiencia.cargo} - {experiencia.empresa} ({experiencia.periodo})"]
    if experiencia.contexto:
        linhas.append(f"Contexto: {experiencia.contexto}")
    if experiencia.responsabilidades:
        linhas.append("Responsabilidades: " + "; ".join(experiencia.responsabilidades))
    if experiencia.conquistas:
        linhas.append("Conquistas: " + "; ".join(experiencia.conquistas))
    if experiencia.skills:
        linhas.append("Skills: " + ", ".join(experiencia.skills))
    return anonimizar_para_envio("\n".join(linhas), contexto) + "\n\n"


def bloco_da_vaga(contexto: ContextoVaga) -> str:
    return f"{linha_cargo_alvo(contexto)}Descrição da vaga-alvo:\n{contexto.descricao_vaga}\n"
