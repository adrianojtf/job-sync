"""Porta de IA da adição rápida de skill do ATS (JOB-0050)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jobsync.curriculo.domain.adicao_de_skill import ExperienciaParaEncaixe, PropostaDeEncaixe
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga


class EncaixadorDeSkillPort(ABC):
    """Contrato para propor onde uma tecnologia cabe em uma responsabilidade já existente."""

    @abstractmethod
    def propor(
        self, skill: str, experiencias: tuple[ExperienciaParaEncaixe, ...], contexto: ContextoVaga
    ) -> tuple[PropostaDeEncaixe, ...]:
        """No máximo uma proposta por experiência; experiência sem encaixe fica sem proposta."""
        raise NotImplementedError
