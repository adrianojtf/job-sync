"""Portas de IA da elucidação guiada por ATS (JOB-0049)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import ItemElucidado, PerguntaDeElucidacao, RespostaDoCandidato
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada


class GeradorDePerguntasDeElucidacaoPort(ABC):
    """Contrato para perguntar ao candidato só o que falta para resolver um achado do ATS."""

    @abstractmethod
    def gerar(
        self, achado: AchadoAts, experiencia: ExperienciaAdaptada | None, contexto: ContextoVaga
    ) -> tuple[PerguntaDeElucidacao, ...]:
        raise NotImplementedError


class RedatorDeElucidacaoPort(ABC):
    """Contrato para transformar as respostas do candidato em itens do currículo."""

    @abstractmethod
    def redigir(
        self,
        achado: AchadoAts,
        experiencia: ExperienciaAdaptada | None,
        respostas: tuple[RespostaDoCandidato, ...],
        contexto: ContextoVaga,
    ) -> tuple[ItemElucidado, ...]:
        """Escreve os itens usando somente o que o candidato informou."""
        raise NotImplementedError
