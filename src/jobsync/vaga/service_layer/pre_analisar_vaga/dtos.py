"""DTO de input para o caso de uso PreAnalisarVaga."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PreAnalisarVagaInputDto:
    """A descrição da vaga a analisar e a pessoa que fez o pedido."""

    descricao_vaga: str
    perfil_identificador: str
