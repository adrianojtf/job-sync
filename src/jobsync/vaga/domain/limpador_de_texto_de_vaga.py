"""Domain Service: limpa o texto de uma vaga antes da análise."""
from __future__ import annotations

import re

_LINK_EM_MARKDOWN = re.compile(r"\[([^\]]*)\]\(\s*https?://[^)\s]*\s*\)")
_URL = re.compile(r"https?://\S+")
_BULLET_VAZIO = re.compile(r"^[ \t]*[*\-\u2022][ \t]*$", re.MULTILINE)
_EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]"
)
_ESPACOS_REPETIDOS = re.compile(r"[ \t]{2,}")
_LINHAS_EM_BRANCO = re.compile(r"\n{3,}")


class LimpadorDeTextoDeVaga:
    """Tira o ruído de cópia e colagem (links de rastreamento, bullets vazios, emojis).

    Não altera o conteúdo: nomes de tecnologia, acentos e símbolos como C#, CI/CD e Node.js ficam.
    """

    def limpar(self, texto: str) -> str:
        limpo = _LINK_EM_MARKDOWN.sub(r"\1", texto)
        limpo = _URL.sub("", limpo)
        limpo = _EMOJI.sub("", limpo)
        limpo = _BULLET_VAZIO.sub("", limpo)
        limpo = "\n".join(_ESPACOS_REPETIDOS.sub(" ", linha).strip() for linha in limpo.splitlines())
        limpo = _LINHAS_EM_BRANCO.sub("\n\n", limpo)
        return limpo.strip()
