"""Elucidação guiada por ATS: perguntas ao candidato e o conteúdo que nasce das respostas (JOB-0049).

Um achado do ATS vira perguntas; as respostas viram itens (conquista, responsabilidade, contexto
ou skill) que o candidato revisa antes de aplicar. Este módulo guarda as regras que não podem
depender de a IA obedecer o prompt: limites, repetição e a guarda contra número inventado.
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto

LIMITE_DE_PERGUNTAS = 3
LIMITE_DE_ITENS = 4

_NUMERO = re.compile(r"\d+(?:[.,]\d+)*")


def _chave_de_skill(skill: str) -> str:
    """Mesma chave de `perfil_estruturado.blocos_experiencia.chave_de_tecnologia`, sem importar o outro domínio."""
    return " ".join(skill.split()).casefold()


@dataclass(frozen=True)
class PerguntaDeElucidacao:
    """Pergunta ao candidato; a opcional (ex.: resultado mensurável) pode ficar sem resposta."""

    texto: str
    obrigatoria: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "texto", (self.texto or "").strip())
        if not self.texto:
            raise ValueError("O texto da pergunta não pode ser vazio.")


@dataclass(frozen=True)
class RespostaDoCandidato:
    """A pergunta feita e o que o candidato respondeu; a resposta pode ficar em branco."""

    pergunta: str
    resposta: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "pergunta", (self.pergunta or "").strip())
        object.__setattr__(self, "resposta", (self.resposta or "").strip())


@dataclass(frozen=True)
class ItemElucidado:
    """Texto redigido a partir das respostas e o destino em que ele entra.

    `substitui` é o texto de uma responsabilidade ou conquista que a experiência já tem: o item então
    é a edição dela, e não um item a mais. Nulo quando o item é novo.
    """

    destino: DestinoDoConteudo
    texto: str
    substitui: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "texto", (self.texto or "").strip())
        if not self.texto:
            raise ValueError("O texto do item elucidado não pode ser vazio.")
        object.__setattr__(self, "substitui", (self.substitui or "").strip() or None)


def perguntas_do_achado(
    destino: DestinoDoConteudo, perguntas: Iterable[PerguntaDeElucidacao]
) -> tuple[PerguntaDeElucidacao, ...]:
    """Ordem preservada, sem repetição, no limite; a opcional só vale para responsabilidade."""
    vistas: set[str] = set()
    resultado: list[PerguntaDeElucidacao] = []
    for pergunta in perguntas:
        chave = normalizar_texto(pergunta.texto)
        if chave in vistas or (not pergunta.obrigatoria and destino is not DestinoDoConteudo.RESPONSABILIDADE):
            continue
        vistas.add(chave)
        resultado.append(pergunta)
    resultado = resultado[:LIMITE_DE_PERGUNTAS]
    if not any(pergunta.obrigatoria for pergunta in resultado):
        raise ValueError("O modelo não devolveu nenhuma pergunta obrigatória.")
    return tuple(resultado)


def numeros_do_texto(texto: str) -> set[str]:
    """Os números em algarismos do texto, sem separador de milhar ou decimal ("1.000" e "1000" valem o mesmo)."""
    return {re.sub(r"[.,]", "", numero) for numero in _NUMERO.findall(texto)}


def separar_itens_com_numero_inventado(
    itens: Iterable[ItemElucidado], fontes: Iterable[str]
) -> tuple[tuple[ItemElucidado, ...], tuple[ItemElucidado, ...]]:
    """Separa os itens cujos números o candidato informou (aceitos) dos que a IA acrescentou (descartados).

    As fontes são as respostas e o texto da experiência. Só números em algarismos são checados.
    """
    permitidos: set[str] = set()
    for fonte in fontes:
        permitidos |= numeros_do_texto(fonte)
    aceitos: list[ItemElucidado] = []
    descartados: list[ItemElucidado] = []
    for item in itens:
        (aceitos if numeros_do_texto(item.texto) <= permitidos else descartados).append(item)
    return tuple(aceitos), tuple(descartados)


def itens_novos(itens: Iterable[ItemElucidado], skills_existentes: Iterable[str]) -> tuple[ItemElucidado, ...]:
    """Sem skill que a experiência já tem e sem texto repetido no mesmo destino, no limite de itens."""
    skills = {_chave_de_skill(skill) for skill in skills_existentes}
    vistos: set[tuple[DestinoDoConteudo, str]] = set()
    resultado: list[ItemElucidado] = []
    for item in itens:
        if item.destino is DestinoDoConteudo.SKILL and _chave_de_skill(item.texto) in skills:
            continue
        chave = (item.destino, normalizar_texto(item.texto))
        if chave in vistos:
            continue
        vistos.add(chave)
        resultado.append(item)
    return tuple(resultado[:LIMITE_DE_ITENS])


def ancorar_substituicoes(
    itens: Iterable[ItemElucidado], responsabilidades: Iterable[str], conquistas: Iterable[str]
) -> tuple[ItemElucidado, ...]:
    """Mantém `substitui` só quando aponta para um item existente do mesmo destino.

    A regra não depende de a IA copiar o texto à risca: o apontamento é comparado sem diferenciar
    caixa nem pontuação e passa a valer com o texto exato da experiência. Apontamento que não bate
    (ou de skill e contexto) vira item novo, e a edição que não muda o texto é descartada.
    """
    existentes = {
        DestinoDoConteudo.RESPONSABILIDADE: tuple(responsabilidades),
        DestinoDoConteudo.CONQUISTA: tuple(conquistas),
    }
    resultado: list[ItemElucidado] = []
    for item in itens:
        original = _texto_existente(existentes.get(item.destino, ()), item.substitui)
        if original is None:
            resultado.append(replace(item, substitui=None))
        elif normalizar_texto(original) != normalizar_texto(item.texto):
            resultado.append(replace(item, substitui=original))
    return tuple(resultado)


def _texto_existente(existentes: Iterable[str], apontado: str | None) -> str | None:
    if apontado is None:
        return None
    alvo = normalizar_texto(apontado)
    return next((texto for texto in existentes if normalizar_texto(texto) == alvo), None)
