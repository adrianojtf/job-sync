"""DTOs de input para o caso de uso AplicarElucidacaoNoPerfil."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo


@dataclass(frozen=True)
class ItemParaOPerfil:
    """Um item aprovado pelo candidato e o campo da experiência em que ele entra.

    `substitui` é o texto da responsabilidade ou conquista que o item edita; nulo para um item novo.
    """

    destino: DestinoDoConteudo
    texto: str
    substitui: str | None = None


@dataclass(frozen=True)
class AplicarElucidacaoNoPerfilInputDto:
    """Os itens aprovados e a experiência do perfil que os recebe."""

    perfil_identificador: str
    experiencia_indice: int
    itens: tuple[ItemParaOPerfil, ...]
