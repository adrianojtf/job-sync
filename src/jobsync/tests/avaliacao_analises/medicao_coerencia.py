"""Calibra o limite de atenção da avaliação de coerência com os gabaritos (JOB-0052, task 8.0).

Mede o score de cada seção dos gabaritos e verifica se uma linha separa as seções que devem ser
sinalizadas das coerentes. O relatório guarda só scores e rótulos, nunca texto de currículo.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from jobsync.curriculo.domain.avaliacao_coerencia import SecaoParaAvaliacao
from jobsync.curriculo.domain.avaliador_coerencia_port import AvaliadorCoerenciaPort
from jobsync.tests.avaliacao_analises.gabarito_coerencia import CasoDeCoerencia


@dataclass(frozen=True)
class ResultadoDeSecao:
    caso: str
    rotulo: str
    score: int
    confianca: float
    sinalizar_esperado: bool
    sinalizada: bool


@dataclass(frozen=True)
class SugestaoDeLimite:
    separa: bool
    limite: int | None
    maior_score_a_sinalizar: int | None
    menor_score_coerente: int | None


def medir_coerencia(avaliador: AvaliadorCoerenciaPort, casos: Sequence[CasoDeCoerencia]) -> list[ResultadoDeSecao]:
    resultados = []
    for caso in casos:
        for esperada in caso.secoes:
            secao = SecaoParaAvaliacao(tipo=esperada.tipo, rotulo=esperada.rotulo, texto=esperada.texto)
            avaliacao = avaliador.avaliar(secao, caso.base_do_perfil, caso.descricao_vaga)
            resultados.append(
                ResultadoDeSecao(
                    caso=caso.id,
                    rotulo=esperada.rotulo,
                    score=avaliacao.score,
                    confianca=avaliacao.confianca_minima,
                    sinalizar_esperado=esperada.sinalizar,
                    sinalizada=avaliacao.sinalizada,
                )
            )
    return resultados


def sugerir_limite(resultados: Sequence[ResultadoDeSecao]) -> SugestaoDeLimite:
    a_sinalizar = [r.score for r in resultados if r.sinalizar_esperado]
    coerentes = [r.score for r in resultados if not r.sinalizar_esperado]
    maior = max(a_sinalizar, default=None)
    menor = min(coerentes, default=None)
    if maior is None or menor is None or maior >= menor:
        return SugestaoDeLimite(False, None, maior, menor)
    return SugestaoDeLimite(True, (maior + menor) // 2, maior, menor)


def gerar_relatorio_de_coerencia(resultados: Sequence[ResultadoDeSecao], sugestao: SugestaoDeLimite) -> str:
    linhas = ["| Caso | Seção | Score | Confiança | Esperado | Sinalizada hoje |", "|---|---|---|---|---|---|"]
    for r in resultados:
        esperado = "sinalizar" if r.sinalizar_esperado else "ok"
        linhas.append(
            f"| {r.caso} | {r.rotulo} | {r.score} | {r.confianca:.2f} | {esperado} | {'sim' if r.sinalizada else 'não'} |"
        )
    if sugestao.separa:
        linhas.append(
            f"\nSeparação: maior score a sinalizar {sugestao.maior_score_a_sinalizar}, "
            f"menor score coerente {sugestao.menor_score_coerente}. Limite sugerido: {sugestao.limite}."
        )
    else:
        linhas.append(
            "\nOs scores não separam as seções a sinalizar das coerentes: não há limite a sugerir. "
            "Revise as rubricas antes de calibrar."
        )
    return "\n".join(linhas)
