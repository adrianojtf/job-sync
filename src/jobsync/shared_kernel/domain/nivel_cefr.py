"""Value Object: nível de idioma no Quadro Europeu Comum de Referência (CEFR), de A1 a C2.

O candidato informa o nível no perfil; o sistema só o compara com o que a vaga exige e nunca o
deduz do nível textual ("Intermediário" não vira B1 nem B2).
"""
from __future__ import annotations

from enum import Enum


class NivelCefr(Enum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"

    @property
    def _posicao(self) -> int:
        return list(NivelCefr).index(self)

    def __lt__(self, outro: object) -> bool:
        if not isinstance(outro, NivelCefr):
            return NotImplemented
        return self._posicao < outro._posicao

    def __le__(self, outro: object) -> bool:
        if not isinstance(outro, NivelCefr):
            return NotImplemented
        return self._posicao <= outro._posicao

    def __gt__(self, outro: object) -> bool:
        if not isinstance(outro, NivelCefr):
            return NotImplemented
        return self._posicao > outro._posicao

    def __ge__(self, outro: object) -> bool:
        if not isinstance(outro, NivelCefr):
            return NotImplemented
        return self._posicao >= outro._posicao

    @classmethod
    def ler(cls, texto: str) -> NivelCefr:
        """Lê "B2", sem diferenciar caixa nem espaços; levanta ValueError se não for um nível CEFR."""
        try:
            return cls((texto or "").strip().upper())
        except ValueError:
            raise ValueError(f"Use um nível CEFR de A1 a C2; recebido: '{texto}'.") from None
