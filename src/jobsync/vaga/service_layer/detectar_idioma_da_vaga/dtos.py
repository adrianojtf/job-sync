"""DTOs para o caso de uso DetectarIdiomaDaVaga."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DetectarIdiomaDaVagaInputDto:
    descricao_vaga: str
