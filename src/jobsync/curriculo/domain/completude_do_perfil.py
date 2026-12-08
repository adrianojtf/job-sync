"""Perguntas que completam o perfil sem inferir nada: produtos, framework do cargo atual e versão (JOB-0053).

As regras são determinísticas e não usam IA. O sistema só pergunta; o que o candidato responde entra
no perfil depois da confirmação dele, e nunca por palpite do sistema.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.shared_kernel.domain.catalogo_equivalencias import CatalogoDeEquivalencias
from jobsync.shared_kernel.domain.periodo import Periodo, PeriodoInvalido

LIMITE_DE_PERGUNTAS_DE_PRODUTOS = 3
"""Estimativa inicial: as experiências mais recentes bastam, e a lista de perguntas continua curta."""


class TipoDePerguntaDeCompletude(Enum):
    PRODUTOS = "PRODUTOS"
    FRAMEWORK_DO_CARGO = "FRAMEWORK_DO_CARGO"
    VERSAO_DA_TECNOLOGIA = "VERSAO_DA_TECNOLOGIA"


@dataclass(frozen=True)
class PerguntaDeCompletude:
    tipo: TipoDePerguntaDeCompletude
    texto: str
    experiencia_indice: int
    tecnologia: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "texto", (self.texto or "").strip())
        if not self.texto:
            raise ValueError("O texto da pergunta não pode ser vazio.")


def perguntas_de_completude(
    experiencias: Sequence[ExperienciaParaAvaliacao], tecnologias_sem_versao: Sequence[str]
) -> tuple[PerguntaDeCompletude, ...]:
    """Produtos, depois o framework do cargo atual, depois as versões que a vaga pede."""
    return (
        *_de_produtos(experiencias),
        *_de_framework_do_cargo_atual(experiencias),
        *_de_versao(experiencias, tecnologias_sem_versao),
    )


def _de_produtos(experiencias: Sequence[ExperienciaParaAvaliacao]) -> list[PerguntaDeCompletude]:
    perguntas = [
        PerguntaDeCompletude(
            TipoDePerguntaDeCompletude.PRODUTOS,
            f"Quais produtos ou sistemas você atendeu como {experiencia.cargo} na {experiencia.empresa}? "
            "Informe os nomes, separados por vírgula.",
            indice,
        )
        for indice, experiencia in enumerate(experiencias)
        if not experiencia.projeto_pessoal and not experiencia.produtos
    ]
    return perguntas[:LIMITE_DE_PERGUNTAS_DE_PRODUTOS]


def _de_framework_do_cargo_atual(experiencias: Sequence[ExperienciaParaAvaliacao]) -> list[PerguntaDeCompletude]:
    return [
        PerguntaDeCompletude(
            TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO,
            f"Qual framework ou ferramenta principal você usa como {experiencia.cargo} na {experiencia.empresa}?",
            indice,
        )
        for indice, experiencia in enumerate(experiencias)
        if not experiencia.projeto_pessoal and not experiencia.skills and _em_andamento(experiencia.periodo)
    ]


def _em_andamento(periodo: str) -> bool:
    try:
        return Periodo.ler(periodo).atual
    except PeriodoInvalido:
        return False


def _de_versao(
    experiencias: Sequence[ExperienciaParaAvaliacao], tecnologias_sem_versao: Sequence[str]
) -> list[PerguntaDeCompletude]:
    catalogo = CatalogoDeEquivalencias()
    perguntas: list[PerguntaDeCompletude] = []
    for tecnologia in tecnologias_sem_versao:
        chave = catalogo.chave_canonica(tecnologia)
        indice = next(
            (
                i
                for i, experiencia in enumerate(experiencias)
                if any(catalogo.chave_canonica(skill) == chave for skill in experiencia.skills)
            ),
            None,
        )
        if indice is None:
            continue
        perguntas.append(
            PerguntaDeCompletude(
                TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA,
                f"Qual versão de {tecnologia} você usou na {experiencias[indice].empresa}?",
                indice,
                tecnologia,
            )
        )
    return perguntas
