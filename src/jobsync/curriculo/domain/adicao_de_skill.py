"""Adição rápida de uma skill do ATS: onde ela cabe em uma responsabilidade existente (JOB-0050).

A IA propõe reescrever uma responsabilidade para incluir a tecnologia. Esta regra, em código,
garante que a reescrita só acrescentou a tecnologia: o prompt sozinho não basta.
"""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.elucidacao import numeros_do_texto
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto

LIMITE_DE_PALAVRAS_NOVAS = 8
"""Quantas palavras a reescrita pode acrescentar, contando as da skill (heurística, a calibrar)."""


@dataclass(frozen=True)
class ExperienciaParaEncaixe:
    """Uma experiência marcada pelo candidato e as responsabilidades que ela já tem."""

    indice: int
    cargo: str
    empresa: str
    responsabilidades: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.indice < 0:
            raise ValueError("O índice da experiência não pode ser negativo.")


@dataclass(frozen=True)
class PropostaDeEncaixe:
    """A responsabilidade de uma experiência e a reescrita que inclui a tecnologia."""

    indice_experiencia: int
    indice_responsabilidade: int
    original: str
    reescrita: str

    def __post_init__(self) -> None:
        if self.indice_experiencia < 0 or self.indice_responsabilidade < 0:
            raise ValueError("Os índices da proposta não podem ser negativos.")
        object.__setattr__(self, "reescrita", (self.reescrita or "").strip())
        if not self.reescrita:
            raise ValueError("A reescrita da proposta não pode ser vazia.")


CONECTORES = frozenset(
    {"com", "em", "no", "na", "nos", "nas", "usando", "utilizando", "via", "atraves", "sobre", "with", "using", "in", "on"}
)
ARTIGOS = frozenset({"o", "a", "os", "as", "the", "de"})
"""Palavras que introduzem a skill na frase (normalizadas): a regra de encaixe, a calibrar com casos reais."""


def _posicoes_da_sequencia(palavras: list[str], sequencia: list[str]) -> list[int]:
    tamanho = len(sequencia)
    return [i for i in range(len(palavras) - tamanho + 1) if palavras[i : i + tamanho] == sequencia]


def _skill_introduzida_por_conector(palavras: list[str], skill: list[str]) -> bool:
    """A skill aparece logo depois de um conector (ou de conector e artigo): é onde ela cabe na frase."""
    for posicao in _posicoes_da_sequencia(palavras, skill):
        anteriores = palavras[max(0, posicao - 2) : posicao]
        if anteriores and (
            anteriores[-1] in CONECTORES or (anteriores[-1] in ARTIGOS and len(anteriores) == 2 and anteriores[0] in CONECTORES)
        ):
            return True
    return False


def _contem_na_ordem(palavras: list[str], dentro_de: list[str]) -> bool:
    restantes = iter(dentro_de)
    return all(palavra in restantes for palavra in palavras)


def reescrita_so_acrescenta_a_skill(original: str, reescrita: str, skill: str) -> bool:
    """A reescrita mantém todas as palavras do original, na ordem, e só acrescenta a skill.

    Vale sobre o texto normalizado (sem caixa, acento ou pontuação). Recusa a reescrita que remove
    ou reordena palavras, que não traz a skill como palavra inteira, que acrescenta mais de
    `LIMITE_DE_PALAVRAS_NOVAS` palavras, que traz um número que o original não tinha, que insere a
    skill sem um conector que a encaixe na frase ou cujo original já cita a skill.
    """
    palavras_originais = normalizar_texto(original).split()
    palavras_novas = normalizar_texto(reescrita).split()
    palavras_da_skill = normalizar_texto(skill).split()
    if not palavras_originais or not palavras_da_skill:
        return False
    acrescentadas = len(palavras_novas) - len(palavras_originais)
    return (
        0 < acrescentadas <= LIMITE_DE_PALAVRAS_NOVAS
        and _contem_na_ordem(palavras_originais, palavras_novas)
        and _contem_na_ordem(palavras_da_skill, palavras_novas)
        and numeros_do_texto(reescrita) <= numeros_do_texto(original) | numeros_do_texto(skill)
        and not _posicoes_da_sequencia(palavras_originais, palavras_da_skill)
        and _skill_introduzida_por_conector(palavras_novas, palavras_da_skill)
    )
