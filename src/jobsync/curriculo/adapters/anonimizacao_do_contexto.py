"""Anonimização do texto do candidato antes de ir ao GPT (JOB-0048)."""
from __future__ import annotations

from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.shared_kernel.domain.anonimizador_de_texto import AnonimizadorDeTexto


def anonimizar_para_envio(texto: str, contexto: ContextoVaga) -> str:
    """Remove nome, e-mail, telefone e links do candidato; sem termos pessoais, ainda limpa contatos."""
    nome_completo, *outros = contexto.termos_pessoais or ("",)
    return AnonimizadorDeTexto.para_nome(nome_completo, *outros).anonimizar(texto)
