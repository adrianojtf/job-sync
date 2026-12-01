"""DTO de input para o caso de uso SugerirTextoDeItem."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.refino import PedidoRefino


@dataclass(frozen=True)
class SugerirTextoDeItemInputDto:
    """O que o candidato escreveu, onde entra, o requisito do ATS, a experiência (se houver) e a vaga."""

    destino: DestinoDoConteudo
    texto: str
    requisito: str
    experiencia: ExperienciaAdaptada | None
    contexto: ContextoVaga
    refino: PedidoRefino = PedidoRefino()
