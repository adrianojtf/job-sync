"""Domain Service: voz, tempo e pessoa de uma frase do currículo, lidos pelo primeiro verbo (JOB-0053).

A regra é determinística e não usa IA. Ela reconhece só os verbos de ação listados aqui, em
português e inglês, e devolve `None` para qualquer frase cujo primeiro termo não seja um deles:
é melhor não apontar uma frase do que apontar errado. A lista cresce com os casos reais.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from jobsync.shared_kernel.domain.menciona_termo import normalizar_para_comparacao


class Voz(Enum):
    ATIVA = "ATIVA"
    PASSIVA = "PASSIVA"
    COM_SUJEITO = "COM_SUJEITO"


class Tempo(Enum):
    PASSADO = "PASSADO"
    PRESENTE = "PRESENTE"


class Pessoa(Enum):
    PRIMEIRA = "PRIMEIRA"
    TERCEIRA = "TERCEIRA"
    INDEFINIDA = "INDEFINIDA"


@dataclass(frozen=True)
class ClassificacaoDaFrase:
    voz: Voz
    tempo: Tempo | None = None
    pessoa: Pessoa = Pessoa.INDEFINIDA


_PRIMEIRO_TERMO = re.compile(r"^[^a-z]*([a-z]+)")
_AUXILIARES_DA_PASSIVA = frozenset({"foi", "foram", "fui", "era", "eram", "sido", "was", "were", "been"})
_SUJEITOS = frozenset({"eu", "nos", "ele", "ela", "eles", "elas", "i", "we", "he", "she", "they"})

_VERBOS_EM_AR = (
    "acelerar", "administrar", "apoiar", "atuar", "automatizar", "aumentar", "configurar", "coordenar",
    "criar", "desenhar", "documentar", "elaborar", "entregar", "estruturar", "executar", "gerenciar",
    "implementar", "integrar", "lancar", "liderar", "melhorar", "mentorar", "migrar", "modelar",
    "monitorar", "operar", "otimizar", "padronizar", "participar", "planejar", "projetar", "refatorar",
    "revisar", "treinar", "testar", "analisar", "reestruturar", "viabilizar", "realizar",
)
_VERBOS_EM_ER = ("desenvolver", "estabelecer", "resolver", "prover")
_VERBOS_EM_IR = ("definir", "garantir", "corrigir")
_VERBOS_EM_ENGLISH = (
    "accelerate", "administer", "analyze", "automate", "configure", "coordinate", "create", "deliver",
    "deploy", "design", "develop", "document", "implement", "improve", "increase", "integrate", "launch",
    "maintain", "manage", "mentor", "migrate", "monitor", "optimize", "plan", "reduce", "refactor",
    "review", "test", "train", "standardize", "structure", "support", "ensure", "define", "establish",
)
_IRREGULARES_EM_INGLES = {
    "build": ("build", "built"), "lead": ("lead", "led"), "write": ("write", "wrote"),
    "run": ("run", "ran"), "drive": ("drive", "drove"), "make": ("make", "made"),
    "ship": ("ship", "shipped"),
}


def _formas_regulares_em_portugues() -> dict[str, tuple[Tempo, Pessoa]]:
    formas: dict[str, tuple[Tempo, Pessoa]] = {}
    sufixos = {
        "ar": ("ei", "ou", "a", "o"),
        "er": ("i", "eu", "e", "o"),
        "ir": ("i", "iu", "e", "o"),
    }
    for conjugacao, verbos in (("ar", _VERBOS_EM_AR), ("er", _VERBOS_EM_ER), ("ir", _VERBOS_EM_IR)):
        for verbo in verbos:
            radical = verbo[: -len(conjugacao)]
            passado_1, passado_3, presente_3, presente_1 = (radical + s for s in sufixos[conjugacao])
            formas[passado_1] = (Tempo.PASSADO, Pessoa.PRIMEIRA)
            formas[passado_3] = (Tempo.PASSADO, Pessoa.TERCEIRA)
            formas[presente_3] = (Tempo.PRESENTE, Pessoa.TERCEIRA)
            formas[presente_1] = (Tempo.PRESENTE, Pessoa.PRIMEIRA)
    return formas


_IRREGULARES_EM_PORTUGUES = {
    "reduzi": (Tempo.PASSADO, Pessoa.PRIMEIRA), "reduziu": (Tempo.PASSADO, Pessoa.TERCEIRA),
    "reduz": (Tempo.PRESENTE, Pessoa.TERCEIRA), "reduzo": (Tempo.PRESENTE, Pessoa.PRIMEIRA),
    "conduzi": (Tempo.PASSADO, Pessoa.PRIMEIRA), "conduziu": (Tempo.PASSADO, Pessoa.TERCEIRA),
    "conduz": (Tempo.PRESENTE, Pessoa.TERCEIRA), "conduzo": (Tempo.PRESENTE, Pessoa.PRIMEIRA),
    "construi": (Tempo.PASSADO, Pessoa.PRIMEIRA), "construiu": (Tempo.PASSADO, Pessoa.TERCEIRA),
    "constroi": (Tempo.PRESENTE, Pessoa.TERCEIRA), "construo": (Tempo.PRESENTE, Pessoa.PRIMEIRA),
    "mantive": (Tempo.PASSADO, Pessoa.PRIMEIRA), "manteve": (Tempo.PASSADO, Pessoa.TERCEIRA),
    "mantem": (Tempo.PRESENTE, Pessoa.TERCEIRA), "mantenho": (Tempo.PRESENTE, Pessoa.PRIMEIRA),
    "dei": (Tempo.PASSADO, Pessoa.PRIMEIRA),
}


def _formas_em_ingles() -> dict[str, Tempo]:
    formas: dict[str, Tempo] = {}
    for base in _VERBOS_EM_ENGLISH:
        formas[base] = Tempo.PRESENTE
        formas[base + ("es" if base.endswith(("ch", "sh", "s", "x")) else "s")] = Tempo.PRESENTE
        formas[base + ("d" if base.endswith("e") else "ed")] = Tempo.PASSADO
    for presente, passado in _IRREGULARES_EM_INGLES.values():
        formas[presente] = Tempo.PRESENTE
        formas[presente + "s"] = Tempo.PRESENTE
        formas[passado] = Tempo.PASSADO
    return formas


_FORMAS_EM_PORTUGUES = {**_formas_regulares_em_portugues(), **_IRREGULARES_EM_PORTUGUES}
_FORMAS_EM_INGLES = _formas_em_ingles()


def classificar(frase: str) -> ClassificacaoDaFrase | None:
    """A voz, o tempo e a pessoa da frase; `None` se o primeiro termo não for um verbo de ação conhecido."""
    encontrado = _PRIMEIRO_TERMO.match(normalizar_para_comparacao(frase or ""))
    if encontrado is None:
        return None
    termo = encontrado.group(1)
    if termo in _AUXILIARES_DA_PASSIVA:
        return ClassificacaoDaFrase(Voz.PASSIVA)
    if termo in _SUJEITOS:
        return ClassificacaoDaFrase(Voz.COM_SUJEITO)
    if termo in _FORMAS_EM_PORTUGUES:
        tempo, pessoa = _FORMAS_EM_PORTUGUES[termo]
        return ClassificacaoDaFrase(Voz.ATIVA, tempo, pessoa)
    if termo in _FORMAS_EM_INGLES:
        return ClassificacaoDaFrase(Voz.ATIVA, _FORMAS_EM_INGLES[termo], Pessoa.INDEFINIDA)
    return None
