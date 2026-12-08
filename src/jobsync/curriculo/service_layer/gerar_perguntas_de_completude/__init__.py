"""Caso de uso: gerar as perguntas que completam o perfil (produtos, framework do cargo atual e versão)."""

from jobsync.curriculo.service_layer.gerar_perguntas_de_completude.dtos import GerarPerguntasDeCompletudeInputDto
from jobsync.curriculo.service_layer.gerar_perguntas_de_completude.service import GerarPerguntasDeCompletude

__all__ = ["GerarPerguntasDeCompletude", "GerarPerguntasDeCompletudeInputDto"]
