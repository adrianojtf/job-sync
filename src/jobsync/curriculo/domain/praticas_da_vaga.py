"""Práticas que a vaga exige e que o histórico do candidato sustenta pelas ferramentas que ele cita.

Regra de negócio, determinística e sem IA: uma prática (ex.: "uso diário de ferramentas de IA para
programar") só entra na adaptação de uma experiência quando a vaga a pede e a própria experiência
cita ao menos uma ferramenta que a engloba. Assim a redação se adapta à vaga sem inventar fato.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from jobsync.shared_kernel.domain.menciona_termo import menciona_termo, menciona_tecnologia


@dataclass(frozen=True)
class Ferramenta:
    """Ferramenta que engloba uma prática; `aliases` são outras grafias do mesmo nome."""

    nome: str
    aliases: tuple[str, ...] = ()
    sensivel_a_caixa: bool = False
    """Nomes comuns ("Cursor") só valem quando escritos como nome próprio."""

    def citada_em(self, texto: str) -> bool:
        return any(self._cita(texto, nome) for nome in (self.nome, *self.aliases))

    def _cita(self, texto: str, nome: str) -> bool:
        if not self.sensivel_a_caixa:
            return menciona_tecnologia(texto, nome)
        return re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", texto) is not None


@dataclass(frozen=True)
class PraticaDaVaga:
    """Prática pedida pela vaga, reconhecida por `gatilhos` na descrição, e as ferramentas que a englobam."""

    descricao: str
    gatilhos: tuple[str, ...]
    ferramentas: tuple[Ferramenta, ...]

    def vaga_pede(self, descricao_vaga: str) -> bool:
        return any(menciona_termo(descricao_vaga, gatilho) for gatilho in self.gatilhos)

    def ferramentas_citadas_em(self, texto: str) -> tuple[str, ...]:
        return tuple(ferramenta.nome for ferramenta in self.ferramentas if ferramenta.citada_em(texto))


@dataclass(frozen=True)
class PraticaSustentada:
    """Prática pedida pela vaga junto das ferramentas que a experiência cita para sustentá-la."""

    descricao: str
    ferramentas: tuple[str, ...]


USO_DE_IA_NO_DESENVOLVIMENTO = PraticaDaVaga(
    descricao="uso diário de ferramentas de IA para programar (AI coding tools) no fluxo de desenvolvimento",
    gatilhos=(
        "ai coding",
        "ai-assisted",
        "ai assisted",
        "ai-powered development",
        "ai tools",
        "ai development tools",
        "ai pair programming",
        "ferramentas de ia",
        "ferramentas com ia",
        "desenvolvimento assistido por ia",
        "programacao assistida por ia",
        "vibe coding",
    ),
    ferramentas=(
        Ferramenta("GitHub Copilot", aliases=("Copilot",)),
        Ferramenta("Cursor", sensivel_a_caixa=True),
        Ferramenta("Claude Code"),
        Ferramenta("Windsurf"),
        Ferramenta("Codex"),
        Ferramenta("ChatGPT"),
        Ferramenta("Gemini Code Assist"),
        Ferramenta("Tabnine"),
        Ferramenta("Amazon Q Developer", aliases=("CodeWhisperer",)),
        Ferramenta("JetBrains AI Assistant", aliases=("JetBrains AI",)),
        Ferramenta("Devin"),
    ),
)

CATALOGO_DE_PRATICAS = (USO_DE_IA_NO_DESENVOLVIMENTO,)


def praticas_sustentadas(
    descricao_vaga: str,
    texto_da_experiencia: str,
    catalogo: tuple[PraticaDaVaga, ...] = CATALOGO_DE_PRATICAS,
) -> tuple[PraticaSustentada, ...]:
    """Práticas que a vaga pede e que a experiência sustenta com ao menos uma ferramenta citada."""
    sustentadas = []
    for pratica in catalogo:
        if not pratica.vaga_pede(descricao_vaga):
            continue
        ferramentas = pratica.ferramentas_citadas_em(texto_da_experiencia)
        if ferramentas:
            sustentadas.append(PraticaSustentada(pratica.descricao, ferramentas))
    return tuple(sustentadas)
