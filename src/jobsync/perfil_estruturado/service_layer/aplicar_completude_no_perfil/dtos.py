"""DTOs de input para o caso de uso AplicarCompletudeNoPerfil."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.completude_do_perfil import TipoDePerguntaDeCompletude


@dataclass(frozen=True)
class RespostaDeCompletude:
    """O que o usuário respondeu a uma pergunta de completude; `tecnologia` só vale para a versão."""

    tipo: TipoDePerguntaDeCompletude
    experiencia_indice: int
    resposta: str
    tecnologia: str | None = None


@dataclass(frozen=True)
class AplicarCompletudeNoPerfilInputDto:
    perfil_identificador: str
    respostas: tuple[RespostaDeCompletude, ...]
    confirmado: bool
    """O usuário revisou as respostas e mandou gravar; sem isso nada entra no perfil."""
