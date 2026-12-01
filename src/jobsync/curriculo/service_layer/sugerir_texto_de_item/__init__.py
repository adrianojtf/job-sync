"""Caso de uso: sugerir o texto de uma responsabilidade ou conquista."""

from jobsync.curriculo.service_layer.sugerir_texto_de_item.dtos import SugerirTextoDeItemInputDto
from jobsync.curriculo.service_layer.sugerir_texto_de_item.service import SugerirTextoDeItem

__all__ = ["SugerirTextoDeItem", "SugerirTextoDeItemInputDto"]
