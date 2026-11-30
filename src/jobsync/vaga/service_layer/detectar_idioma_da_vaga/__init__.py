"""Caso de uso para detectar o idioma de uma descrição de vaga."""

from jobsync.vaga.service_layer.detectar_idioma_da_vaga.dtos import DetectarIdiomaDaVagaInputDto
from jobsync.vaga.service_layer.detectar_idioma_da_vaga.service import DetectarIdiomaDaVaga
from jobsync.vaga.service_layer.detectar_idioma_da_vaga.validator import (
    DetectarIdiomaDaVagaInputValidator,
)

__all__ = [
    "DetectarIdiomaDaVaga",
    "DetectarIdiomaDaVagaInputDto",
    "DetectarIdiomaDaVagaInputValidator",
]
