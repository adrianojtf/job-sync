"""Anonimização do texto do candidato antes de ir ao GPT (JOB-0048)."""
from __future__ import annotations

from collections.abc import Sequence

from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.shared_kernel.domain.anonimizador_de_texto import AnonimizadorDeTexto


def anonimizar_com_termos(texto: str, termos_pessoais: Sequence[str]) -> str:
    """Remove nome, e-mail, telefone e links do candidato; sem termos pessoais, ainda limpa contatos."""
    nome_completo, *outros = termos_pessoais or ("",)
    return AnonimizadorDeTexto.para_nome(nome_completo, *outros).anonimizar(texto)


def anonimizar_para_envio(texto: str, contexto: ContextoVaga) -> str:
    """Anonimiza com os termos pessoais do contexto da vaga."""
    return anonimizar_com_termos(texto, contexto.termos_pessoais)
