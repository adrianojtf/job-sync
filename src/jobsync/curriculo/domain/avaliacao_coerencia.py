"""Modelos de domínio para avaliar a coerência do currículo adaptado em revisão (JOB-0052).

A avaliação compara cada seção do rascunho com o perfil de origem e a vaga. O resultado é um
aviso: nunca bloqueia a edição, o salvamento nem a geração do PDF.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType

from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.shared_kernel.domain.score_avaliacao import (
    ResultadoDimensaoAvaliacao,
    calcular_score_geral,
)
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto

LIMITE_DE_ATENCAO = 60
"""Score abaixo do qual a seção é sinalizada. Valor provisório, a calibrar com gabaritos (JOB-0052, task 8.0)."""

CONFIANCA_MINIMA = 0.5
"""Confiança abaixo da qual a seção é sinalizada. Valor provisório, a calibrar (JOB-0052, task 8.0)."""

ACAO_SEM_CORRESPONDENCIA = (
    "Não encontramos esta experiência no seu perfil. Confira se empresa e período estão iguais "
    "aos do perfil, ou revise o texto com cuidado."
)


class TipoSecaoAvaliada(Enum):
    RESUMO = "resumo"
    EXPERIENCIA = "experiencia"
    COMPETENCIAS = "competencias"
    RASCUNHO_INTEIRO = "rascunho_inteiro"


class DimensaoCoerencia(str, Enum):
    FIDELIDADE_PERFIL = "fidelidade_perfil"
    PLAUSIBILIDADE_CONQUISTAS = "plausibilidade_conquistas"
    ADERENCIA_VAGA = "aderencia_vaga"
    COERENCIA_INTERNA = "coerencia_interna"
    CONSISTENCIA_IDIOMA = "consistencia_idioma"


_DIMENSOES_POR_TIPO: Mapping[TipoSecaoAvaliada, tuple[DimensaoCoerencia, ...]] = MappingProxyType(
    {
        TipoSecaoAvaliada.RESUMO: (
            DimensaoCoerencia.FIDELIDADE_PERFIL,
            DimensaoCoerencia.ADERENCIA_VAGA,
        ),
        TipoSecaoAvaliada.EXPERIENCIA: (
            DimensaoCoerencia.FIDELIDADE_PERFIL,
            DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS,
            DimensaoCoerencia.ADERENCIA_VAGA,
        ),
        TipoSecaoAvaliada.COMPETENCIAS: (
            DimensaoCoerencia.FIDELIDADE_PERFIL,
            DimensaoCoerencia.ADERENCIA_VAGA,
        ),
        TipoSecaoAvaliada.RASCUNHO_INTEIRO: (
            DimensaoCoerencia.COERENCIA_INTERNA,
            DimensaoCoerencia.CONSISTENCIA_IDIOMA,
        ),
    }
)

_ACOES_SUGERIDAS: Mapping[DimensaoCoerencia, str] = MappingProxyType(
    {
        DimensaoCoerencia.FIDELIDADE_PERFIL: (
            "Confira se esta seção descreve algo que consta no seu perfil."
        ),
        DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS: (
            "Revise as conquistas: confirme que os resultados e números são verdadeiros e que você "
            "consegue explicá-los numa entrevista."
        ),
        DimensaoCoerencia.ADERENCIA_VAGA: (
            "Ajuste o texto para destacar o que a vaga pede, usando só o que você realmente fez."
        ),
        DimensaoCoerencia.COERENCIA_INTERNA: (
            "Procure contradições entre as seções, como anos de experiência que não batem com as datas."
        ),
        DimensaoCoerencia.CONSISTENCIA_IDIOMA: (
            "Padronize o idioma e o tom do texto em todas as seções."
        ),
    }
)


def acao_sugerida(dimensao: DimensaoCoerencia) -> str:
    """Texto fixo, sem IA, que orienta a revisão de uma dimensão fraca."""
    return _ACOES_SUGERIDAS[dimensao]


@dataclass(frozen=True)
class SecaoParaAvaliacao:
    """Trecho do rascunho a avaliar, com o rótulo mostrado ao usuário."""

    tipo: TipoSecaoAvaliada
    rotulo: str
    texto: str

    def __post_init__(self) -> None:
        if not self.rotulo or not self.rotulo.strip():
            raise ValueError("O rótulo da seção a avaliar é obrigatório.")
        if not self.texto or not self.texto.strip():
            raise ValueError("O texto da seção a avaliar é obrigatório.")

    @property
    def dimensoes(self) -> tuple[DimensaoCoerencia, ...]:
        return _DIMENSOES_POR_TIPO[self.tipo]


@dataclass(frozen=True)
class AvaliacaoSecao:
    """Resultado de uma seção: scores por dimensão, score da seção e se pede atenção do usuário.

    `sem_correspondencia_no_perfil` marca a experiência do rascunho que não foi encontrada no
    perfil: a fidelidade não é avaliada e a seção é sinalizada de forma explícita.
    """

    tipo: TipoSecaoAvaliada
    rotulo: str
    dimensoes: Mapping[DimensaoCoerencia, ResultadoDimensaoAvaliacao]
    sem_correspondencia_no_perfil: bool = False

    def __post_init__(self) -> None:
        if not self.rotulo or not self.rotulo.strip():
            raise ValueError("O rótulo da seção avaliada é obrigatório.")
        if self.sem_correspondencia_no_perfil and self.tipo is not TipoSecaoAvaliada.EXPERIENCIA:
            raise ValueError("Só uma experiência pode ficar sem correspondência no perfil.")
        esperadas = set(_DIMENSOES_POR_TIPO[self.tipo])
        if self.sem_correspondencia_no_perfil:
            esperadas.discard(DimensaoCoerencia.FIDELIDADE_PERFIL)
        if set(self.dimensoes) != esperadas:
            raise ValueError("As dimensões avaliadas não correspondem às que cabem ao tipo da seção.")
        object.__setattr__(self, "dimensoes", MappingProxyType(dict(self.dimensoes)))

    @property
    def score(self) -> int:
        return calcular_score_geral(tuple(self.dimensoes.values()))

    @property
    def confianca_minima(self) -> float:
        return min(resultado.confianca for resultado in self.dimensoes.values())

    @property
    def sinalizada(self) -> bool:
        return self.sem_correspondencia_no_perfil or self.score < LIMITE_DE_ATENCAO or any(
            self._pede_atencao(resultado) for resultado in self.dimensoes.values()
        )

    @property
    def acoes_sugeridas(self) -> tuple[str, ...]:
        acoes = [ACAO_SEM_CORRESPONDENCIA] if self.sem_correspondencia_no_perfil else []
        acoes.extend(
            acao_sugerida(dimensao)
            for dimensao in _DIMENSOES_POR_TIPO[self.tipo]
            if dimensao in self.dimensoes and self._pede_atencao(self.dimensoes[dimensao])
        )
        return tuple(acoes)

    @staticmethod
    def _pede_atencao(resultado: ResultadoDimensaoAvaliacao) -> bool:
        return resultado.score < LIMITE_DE_ATENCAO or resultado.confianca < CONFIANCA_MINIMA


@dataclass(frozen=True)
class AvaliacaoCoerencia:
    secoes: tuple[AvaliacaoSecao, ...]

    def __post_init__(self) -> None:
        secoes = tuple(self.secoes)
        if not secoes:
            raise ValueError("A avaliação de coerência precisa de ao menos uma seção.")
        object.__setattr__(self, "secoes", secoes)

    @property
    def score_geral(self) -> int:
        return calcular_score_geral(
            tuple(
                ResultadoDimensaoAvaliacao(
                    score=secao.score, nivel=secao.tipo.value, confianca=secao.confianca_minima
                )
                for secao in self.secoes
            )
        )

    @property
    def secoes_sinalizadas(self) -> tuple[AvaliacaoSecao, ...]:
        return tuple(secao for secao in self.secoes if secao.sinalizada)


def casar_experiencia(
    empresa: str,
    periodo: str,
    cargo: str,
    candidatas: Sequence[ExperienciaParaAvaliacao],
) -> ExperienciaParaAvaliacao | None:
    """Acha, no perfil, a experiência do rascunho, por empresa e período sem caixa nem acento.

    Se mais de uma tem a mesma empresa e período, prefere a de mesmo cargo; sem empate pelo cargo,
    fica a primeira. Devolve None quando nada corresponde, ou quando a empresa vem em branco.
    """
    empresa_chave = normalizar_texto(empresa)
    if not empresa_chave:
        return None
    periodo_chave = normalizar_texto(periodo)
    iguais = [
        candidata
        for candidata in candidatas
        if normalizar_texto(candidata.empresa) == empresa_chave
        and normalizar_texto(candidata.periodo) == periodo_chave
    ]
    if not iguais:
        return None
    cargo_chave = normalizar_texto(cargo)
    return next(
        (candidata for candidata in iguais if normalizar_texto(candidata.cargo) == cargo_chave),
        iguais[0],
    )
