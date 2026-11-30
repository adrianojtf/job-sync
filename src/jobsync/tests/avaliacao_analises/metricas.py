"""Métricas de comparação entre o resultado das análises e os gabaritos."""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from jobsync.tests.avaliacao_analises.gabarito import RequisitoEsperado

_COBERTAS = ("COBERTO_COM_EVIDENCIA", "APENAS_CITADO")
_COBERTAS_OU_PROXIMAS = _COBERTAS + ("ADJACENTE", "PARCIAL")


def normalizar_nome(nome: str) -> str:
    sem_acento = "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", nome.strip())
        if not unicodedata.combining(caractere)
    )
    return sem_acento.casefold()


def _indexar(valores: Mapping[str, str]) -> dict[str, str]:
    return {normalizar_nome(nome): valor for nome, valor in valores.items()}


@dataclass(frozen=True)
class ResultadoConcordancia:
    comparaveis: int
    iguais: int
    nao_encontrados: tuple[str, ...]

    @property
    def percentual(self) -> float | None:
        if self.comparaveis == 0:
            return None
        return round(100 * self.iguais / self.comparaveis, 1)


class CalculadorDeConcordancia:
    def calcular(
        self,
        esperados: Sequence[RequisitoEsperado],
        importancias_obtidas: Mapping[str, str | None],
    ) -> ResultadoConcordancia:
        obtidas = _indexar({nome: valor for nome, valor in importancias_obtidas.items() if valor})
        comparaveis = 0
        iguais = 0
        nao_encontrados: list[str] = []
        for esperado in esperados:
            obtida = obtidas.get(normalizar_nome(esperado.nome))
            if obtida is None:
                nao_encontrados.append(esperado.nome)
                continue
            comparaveis += 1
            if obtida == esperado.importancia:
                iguais += 1
        return ResultadoConcordancia(comparaveis, iguais, tuple(nao_encontrados))


@dataclass(frozen=True)
class ErrosDeCasamento:
    falsos_positivos: tuple[str, ...]
    falsos_negativos: tuple[str, ...]
    cobertos_por_grupo: tuple[str, ...] = ()


class CalculadorDeErrosDeCasamento:
    def calcular(
        self,
        esperados: Sequence[RequisitoEsperado],
        situacoes_obtidas: Mapping[str, str],
    ) -> ErrosDeCasamento:
        obtidas = _indexar(situacoes_obtidas)
        falsos_positivos: list[str] = []
        falsos_negativos: list[str] = []
        cobertos_por_grupo: list[str] = []
        for esperado in esperados:
            situacao_esperada = esperado.situacao_no_curriculo_base
            obtida = obtidas.get(normalizar_nome(esperado.nome))
            if situacao_esperada is None or obtida is None:
                continue
            if situacao_esperada == "AUSENTE" and obtida in _COBERTAS:
                (cobertos_por_grupo if esperado.grupo else falsos_positivos).append(esperado.nome)
            elif situacao_esperada in _COBERTAS_OU_PROXIMAS and obtida == "AUSENTE":
                falsos_negativos.append(esperado.nome)
        return ErrosDeCasamento(tuple(falsos_positivos), tuple(falsos_negativos), tuple(cobertos_por_grupo))


class CalculadorDeConsistencia:
    def calcular(self, execucoes: Sequence[Mapping[str, str]]) -> float | None:
        if len(execucoes) < 2:
            return None
        chaves = set(execucoes[0])
        for execucao in execucoes[1:]:
            chaves &= set(execucao)
        if not chaves:
            return 0.0
        estaveis = sum(1 for chave in chaves if len({execucao[chave] for execucao in execucoes}) == 1)
        return round(100 * estaveis / len(chaves), 1)


def variacao_da_nota(nota_atual: int, nota_nova: int | None) -> int | None:
    if nota_nova is None:
        return None
    return nota_nova - nota_atual
