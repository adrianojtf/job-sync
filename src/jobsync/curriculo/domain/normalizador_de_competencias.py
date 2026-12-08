"""Serviço de domínio: deixa a lista de competências limpa, sem repetição e só com itens técnicos (JOB-0053).

Três regras, todas determinísticas:
- sinônimos e variações de grafia do mesmo item viram um só, na forma canônica do catálogo de
  equivalências ("Postgres" e "PostgreSQL" viram "PostgreSQL");
- um item fora do catálogo mantém a grafia do usuário e, entre grafias que só diferem em caixa ou
  acento, vale a primeira que não está toda em minúsculas;
- item de domínio de negócio, soft skill ou atividade de suporte não é competência técnica.

A lista de itens não técnicos é fixa e cresce com os casos reais: o que ela não conhece fica na lista.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from jobsync.shared_kernel.domain.catalogo_equivalencias import CatalogoDeEquivalencias
from jobsync.shared_kernel.domain.menciona_termo import contem_palavra, normalizar_para_comparacao

_FRASES_QUE_MARCAM_NAO_TECNICO = (
    "contas a receber",
    "contas a pagar",
    "faturamento",
    "cobranca",
    "contabilidade",
    "folha de pagamento",
    "recursos humanos",
    "atendimento",
    "suporte",
    "support",
    "help desk",
    "service desk",
)
"""Domínio de negócio e atividades de suporte: o item é descartado se tiver uma dessas frases."""

_FRASES_NAO_TECNICAS_EXATAS = frozenset(
    {
        "comunicacao",
        "lideranca",
        "trabalho em equipe",
        "proatividade",
        "organizacao",
        "gestao de tempo",
        "gestao de pessoas",
        "resolucao de problemas",
        "pensamento critico",
        "criatividade",
        "adaptabilidade",
        "colaboracao",
        "negociacao",
        "soft skills",
        "communication",
        "leadership",
        "teamwork",
        "problem solving",
        "time management",
        "critical thinking",
    }
)
"""Soft skills: só o item inteiro é descartado, porque "Comunicação entre serviços" é técnico."""

_ESPACOS = re.compile(r"\s+")


@dataclass(frozen=True)
class ResultadoDaNormalizacao:
    itens: tuple[str, ...]
    """Os itens técnicos, na forma canônica, sem repetição e na ordem da primeira ocorrência."""
    descartados: tuple[str, ...]
    """Os itens que não são técnicos, como o usuário os escreveu, disponíveis para a revisão."""
    fundidos: int
    """Quantos itens repetiam outro (sinônimo ou variação de grafia) e foram unidos a ele."""


class NormalizadorDeCompetencias:
    def __init__(self, catalogo: CatalogoDeEquivalencias | None = None) -> None:
        self._catalogo = catalogo or CatalogoDeEquivalencias()

    def normalizar(self, itens: Sequence[str]) -> tuple[str, ...]:
        return self.analisar(itens).itens

    def analisar(self, itens: Sequence[str]) -> ResultadoDaNormalizacao:
        grafias: dict[str, str] = {}
        descartados: list[str] = []
        fundidos = 0
        for item in itens:
            limpo = _ESPACOS.sub(" ", item).strip()
            if not limpo:
                continue
            if not self.eh_tecnico(limpo):
                descartados.append(limpo)
                continue
            chave = self._chave(limpo)
            if chave not in grafias:
                grafias[chave] = self._grafia_do_catalogo(limpo) or limpo
                continue
            fundidos += 1
            if grafias[chave].islower() and not limpo.islower() and not self._grafia_do_catalogo(limpo):
                grafias[chave] = limpo
        return ResultadoDaNormalizacao(tuple(grafias.values()), tuple(descartados), fundidos)

    def forma_canonica(self, item: str) -> str:
        limpo = _ESPACOS.sub(" ", item).strip()
        return self._grafia_do_catalogo(limpo) or limpo

    def mesmo_item(self, um: str, outro: str) -> bool:
        return self._chave(um) == self._chave(outro)

    @staticmethod
    def eh_tecnico(item: str) -> bool:
        normalizado = _ESPACOS.sub(" ", normalizar_para_comparacao(item))
        if normalizado in _FRASES_NAO_TECNICAS_EXATAS:
            return False
        return not any(contem_palavra(normalizado, frase) for frase in _FRASES_QUE_MARCAM_NAO_TECNICO)

    def _chave(self, item: str) -> str:
        entrada = self._catalogo.entrada_do_termo(_ESPACOS.sub(" ", item).strip())
        if entrada is not None:
            return entrada.canonico
        return _ESPACOS.sub(" ", normalizar_para_comparacao(item))

    def _grafia_do_catalogo(self, item: str) -> str | None:
        entrada = self._catalogo.entrada_do_termo(item)
        return entrada.exibicao if entrada is not None else None
