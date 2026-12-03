"""Porta para avaliar a coerência de uma seção do currículo adaptado."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jobsync.curriculo.domain.avaliacao_coerencia import AvaliacaoSecao, SecaoParaAvaliacao


class AvaliadorCoerenciaPort(ABC):
    """Contrato de avaliação estruturada de uma seção contra a base do perfil e a vaga."""

    @abstractmethod
    def avaliar(
        self,
        secao: SecaoParaAvaliacao,
        base: str,
        descricao_vaga: str,
        termos_pessoais: tuple[str, ...] = (),
    ) -> AvaliacaoSecao:
        """Avalia a seção. `base` é o texto do perfil que a sustenta; vazio, quando não há correspondência.

        `termos_pessoais` (nome, e-mail, links do candidato) são removidos do texto antes de ele sair
        para o provedor.
        """
        raise NotImplementedError
