"""Caso de uso: gravar no perfil as respostas de completude que o usuário confirmou."""

from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil.dtos import (
    AplicarCompletudeNoPerfilInputDto,
    RespostaDeCompletude,
)
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil.service import (
    AplicarCompletudeNoPerfil,
)

__all__ = ["AplicarCompletudeNoPerfil", "AplicarCompletudeNoPerfilInputDto", "RespostaDeCompletude"]
