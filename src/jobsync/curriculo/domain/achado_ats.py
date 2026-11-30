"""Achado do ATS: um requisito da vaga com o destino do conteúdo que o resolve (JOB-0049).

O ATS aponta o que falta; o achado diz também onde o conteúdo novo cabe no currículo
(conquista, responsabilidade, contexto ou skill), que tipo de evidência ele pede
(resultado que mudou algo ou uso que aplicou algo) e em qual experiência.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DestinoDoConteudo(Enum):
    CONQUISTA = "conquista"
    RESPONSABILIDADE = "responsabilidade"
    CONTEXTO = "contexto"
    SKILL = "skill"


class TipoDeEvidencia(Enum):
    RESULTADO = "resultado"
    USO = "uso"


def _enum_ou_none(tipo_enum, valor):
    if not isinstance(valor, str):
        return None
    try:
        return tipo_enum(valor.strip().lower())
    except ValueError:
        return None


@dataclass(frozen=True)
class AchadoAts:
    """Requisito da vaga, se é ajuste de redação ou lacuna real, e onde o conteúdo novo entra."""

    requisito: str
    lacuna_real: bool
    destino: DestinoDoConteudo
    tipo_evidencia: TipoDeEvidencia
    indice_experiencia: int | None = None
    """Posição da experiência alvo no currículo analisado; nulo quando não há uma compatível."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "requisito", (self.requisito or "").strip())
        if not self.requisito:
            raise ValueError("O requisito do achado não pode ser vazio.")
        if self.indice_experiencia is not None and self.indice_experiencia < 0:
            raise ValueError("O índice da experiência não pode ser negativo.")

    @classmethod
    def de_resposta(
        cls,
        requisito: str,
        lacuna_real: bool,
        destino: object,
        tipo_evidencia: object,
        indice_experiencia: object,
        quantidade_experiencias: int,
    ) -> AchadoAts:
        """Constrói o achado a partir da resposta bruta da IA, sem depender de ela obedecer o formato."""
        destino_valido = _enum_ou_none(DestinoDoConteudo, destino) or DestinoDoConteudo.RESPONSABILIDADE
        tipo_padrao = (
            TipoDeEvidencia.RESULTADO if destino_valido is DestinoDoConteudo.CONQUISTA else TipoDeEvidencia.USO
        )
        tipo_valido = _enum_ou_none(TipoDeEvidencia, tipo_evidencia) or tipo_padrao
        indice_valido = (
            indice_experiencia
            if isinstance(indice_experiencia, int)
            and not isinstance(indice_experiencia, bool)
            and 0 <= indice_experiencia < quantidade_experiencias
            else None
        )
        return cls(requisito, lacuna_real, destino_valido, tipo_valido, indice_valido)
