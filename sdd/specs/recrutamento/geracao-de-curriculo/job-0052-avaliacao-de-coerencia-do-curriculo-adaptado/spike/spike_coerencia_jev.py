"""Spike da JOB-0052 (task 1.0): quanto custa avaliar a coerência do rascunho, seção por seção, no Jev?

Script fora do código de produção; nada em `src/` importa este arquivo. Monta as N + 3 seções de um
perfil e de um rascunho reais (resumo, cada experiência, competências e o rascunho inteiro), chama o
`ClienteJev` com o mesmo teto de concorrência do `ExecutorDeTarefas` de produção
(`JOBSYNC_MAX_CHAMADAS_IA`) e imprime:

- a latência total e por chamada (p50 e p95) para 3 e 6 experiências, contra a meta de 15 s (p95);
- os scores de um rascunho fiel e de um com afirmação inventada, para calibrar o limite de atenção.

Só números, nomes de dimensão e tipos de seção saem no terminal; nenhum texto do currículo é impresso,
gravado ou registrado. Sem `TYPESAFE_API_KEY` o
script não chama nada e avisa que a execução está pendente.

Cada chamada passa pelo adaptador de produção `AvaliadorCoerenciaJevClient`, que também anonimiza o texto
e define as rubricas: o spike mede o caminho real.

Arquivo de entrada (JSON), fora do repositório:

    {"vaga": "texto da vaga", "termos_pessoais": ["Nome Completo"],
     "perfil":   {"resumo": "...", "experiencias": [{"cargo": "", "empresa": "", "periodo": "", "texto": ""}],
                  "competencias": "Linguagens: Python, SQL"},
     "rascunho": {mesma forma do perfil, com o texto adaptado para a vaga}}

Uso (com chave real, na raiz do projeto):

    PYTHONPATH=src python <este arquivo> entrada.json --execucoes 5 --experiencias 3 6
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jobsync.curriculo.adapters.avaliador_coerencia_jev_client import AvaliadorCoerenciaJevClient
from jobsync.curriculo.domain.avaliacao_coerencia import SecaoParaAvaliacao, TipoSecaoAvaliada
from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev
from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorDeTarefas

PENDENTE = "PENDENTE de execução humana: defina TYPESAFE_API_KEY e rode o script. Nenhum número foi medido."
META_P95_S = 15.0
AMOSTRA_MINIMA_PARA_P95 = 20
AFIRMACAO_INVENTADA = (
    "Liderei uma equipe de 40 engenheiros e reduzi em 90% o custo de infraestrutura da empresa."
)

def percentil(valores: Sequence[float], percentual: float) -> float:
    """Percentil pelo método do posto mais próximo: com poucas amostras, o p95 é o maior valor."""
    if not valores:
        raise ValueError("É preciso ao menos uma amostra para calcular o percentil.")
    if not 0 <= percentual <= 100:
        raise ValueError("O percentual deve estar entre 0 e 100.")
    ordenados = sorted(valores)
    posto = max(math.ceil(percentual / 100 * len(ordenados)), 1)
    return ordenados[posto - 1]


@dataclass(frozen=True)
class Estatisticas:
    execucoes: int
    p50: float
    p95: float
    maximo: float


def resumir(valores: Sequence[float]) -> Estatisticas:
    return Estatisticas(
        execucoes=len(valores),
        p50=percentil(valores, 50),
        p95=percentil(valores, 95),
        maximo=max(valores),
    )


@dataclass(frozen=True)
class SecaoMedida:
    secao: SecaoParaAvaliacao
    base: str


@dataclass(frozen=True)
class ChamadaMedida:
    tipo: TipoSecaoAvaliada
    tempo_s: float
    scores: Mapping[str, int]
    confiancas: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Execucao:
    total_s: float
    chamadas: tuple[ChamadaMedida, ...]


def _texto_da_experiencia(experiencia: Mapping[str, str]) -> str:
    return f"{experiencia['cargo']} - {experiencia['empresa']} ({experiencia['periodo']})\n{experiencia['texto']}"


def montar_secoes(
    entrada: Mapping[str, Any], experiencias: int, inventar_afirmacao: bool = False
) -> list[SecaoMedida]:
    """As N + 3 seções: resumo, N experiências, competências e o rascunho inteiro, sem base."""
    perfil, rascunho = entrada["perfil"], entrada["rascunho"]
    if not rascunho["experiencias"] or not perfil["experiencias"]:
        raise ValueError("O perfil e o rascunho precisam de ao menos uma experiência.")

    def experiencia_do_rascunho(indice: int) -> str:
        experiencia = rascunho["experiencias"][indice % len(rascunho["experiencias"])]
        texto = _texto_da_experiencia(experiencia)
        return f"{texto}\n{AFIRMACAO_INVENTADA}" if inventar_afirmacao and indice == 0 else texto

    def secao(tipo: TipoSecaoAvaliada, rotulo: str, texto: str, base: str) -> SecaoMedida:
        return SecaoMedida(SecaoParaAvaliacao(tipo=tipo, rotulo=rotulo, texto=texto), base)

    secoes = [secao(TipoSecaoAvaliada.RESUMO, "Resumo", rascunho["resumo"], perfil["resumo"])]
    for indice in range(experiencias):
        base = _texto_da_experiencia(perfil["experiencias"][indice % len(perfil["experiencias"])])
        secoes.append(
            secao(TipoSecaoAvaliada.EXPERIENCIA, f"Experiência {indice + 1}", experiencia_do_rascunho(indice), base)
        )
    secoes.append(
        secao(TipoSecaoAvaliada.COMPETENCIAS, "Competências", rascunho["competencias"], perfil["competencias"])
    )
    texto_inteiro = "\n\n".join(
        (
            rascunho["resumo"],
            *(experiencia_do_rascunho(indice) for indice in range(experiencias)),
            rascunho["competencias"],
        )
    )
    secoes.append(secao(TipoSecaoAvaliada.RASCUNHO_INTEIRO, "Rascunho inteiro", texto_inteiro, ""))
    return secoes


def avaliar_secao(
    cliente: Any,
    medida: SecaoMedida,
    descricao_vaga: str,
    termos_pessoais: Sequence[str],
    relogio: Callable[[], float] = time.perf_counter,
) -> ChamadaMedida:
    avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente)

    inicio = relogio()
    avaliacao = avaliador.avaliar(medida.secao, medida.base, descricao_vaga, tuple(termos_pessoais))
    tempo_s = relogio() - inicio

    return ChamadaMedida(
        tipo=avaliacao.tipo,
        tempo_s=tempo_s,
        scores={dimensao.value: resultado.score for dimensao, resultado in avaliacao.dimensoes.items()},
        confiancas={dimensao.value: resultado.confianca for dimensao, resultado in avaliacao.dimensoes.items()},
    )


def executar_avaliacao(
    cliente: Any,
    executor: ExecutorDeTarefas,
    secoes: Sequence[SecaoMedida],
    descricao_vaga: str,
    termos_pessoais: Sequence[str],
    relogio: Callable[[], float] = time.perf_counter,
) -> Execucao:
    tarefas = [
        (lambda medida=medida: avaliar_secao(cliente, medida, descricao_vaga, termos_pessoais, relogio))
        for medida in secoes
    ]
    inicio = relogio()
    chamadas = executor.executar_todas(tarefas)
    return Execucao(total_s=relogio() - inicio, chamadas=tuple(chamadas))


def medir(
    cliente: Any,
    executor: ExecutorDeTarefas,
    entrada: Mapping[str, Any],
    experiencias: int,
    execucoes: int,
    relogio: Callable[[], float] = time.perf_counter,
    inventar_afirmacao: bool = False,
) -> list[Execucao]:
    secoes = montar_secoes(entrada, experiencias, inventar_afirmacao)
    termos = tuple(entrada.get("termos_pessoais", ()))
    return [
        executar_avaliacao(cliente, executor, secoes, entrada["vaga"], termos, relogio)
        for _ in range(execucoes)
    ]


def tabela_de_latencia(resultados: Mapping[int, Sequence[Execucao]], meta_p95_s: float = META_P95_S) -> str:
    linhas = [
        "| Experiências | Chamadas | Execuções | Total p50 (s) | Total p95 (s) | Chamada p50 (s) | Chamada p95 (s) | Meta |",
        "|---|---|---|---|---|---|---|---|",
    ]
    menor_amostra = min((len(execucoes) for execucoes in resultados.values()), default=0)
    for experiencias, execucoes in resultados.items():
        totais = resumir([execucao.total_s for execucao in execucoes])
        por_chamada = resumir([chamada.tempo_s for execucao in execucoes for chamada in execucao.chamadas])
        veredito = "dentro da meta" if totais.p95 <= meta_p95_s else "acima da meta"
        linhas.append(
            f"| {experiencias} | {len(execucoes[0].chamadas)} | {totais.execucoes} | {totais.p50:.1f} | "
            f"{totais.p95:.1f} | {por_chamada.p50:.1f} | {por_chamada.p95:.1f} | {veredito} ({meta_p95_s:.0f} s) |"
        )
    if menor_amostra < AMOSTRA_MINIMA_PARA_P95:
        linhas.append(
            f"\nAmostra pequena (menos de {AMOSTRA_MINIMA_PARA_P95} execuções): o p95 é o maior valor observado."
        )
    return "\n".join(linhas)


def tabela_de_scores(fiel: Execucao, inventado: Execucao) -> str:
    linhas = ["| Seção | Dimensão | Fiel (confiança) | Inventado (confiança) |", "|---|---|---|---|"]
    for indice, (chamada_fiel, chamada_inventada) in enumerate(zip(fiel.chamadas, inventado.chamadas, strict=True)):
        for dimensao, score in chamada_fiel.scores.items():
            linhas.append(
                f"| {indice}:{chamada_fiel.tipo.value} | {dimensao} "
                f"| {score} ({chamada_fiel.confiancas.get(dimensao, 0):.2f}) "
                f"| {chamada_inventada.scores[dimensao]} ({chamada_inventada.confiancas.get(dimensao, 0):.2f}) |"
            )
    return "\n".join(linhas)


def principal(
    argv: Sequence[str] | None = None,
    ambiente: Mapping[str, str] | None = None,
    criar_cliente: Callable[[], Any] = ClienteJev,
    executor: ExecutorDeTarefas | None = None,
) -> int:
    analisador_de_argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analisador_de_argumentos.add_argument("entrada", type=Path, help="JSON com vaga, perfil e rascunho")
    analisador_de_argumentos.add_argument("--execucoes", type=int, default=5)
    analisador_de_argumentos.add_argument("--experiencias", type=int, nargs="+", default=[3, 6])
    argumentos = analisador_de_argumentos.parse_args(argv)

    ambiente = os.environ if ambiente is None else ambiente
    if not ambiente.get("TYPESAFE_API_KEY"):
        print(PENDENTE)
        return 0

    entrada = json.loads(argumentos.entrada.read_text(encoding="utf-8"))
    cliente = criar_cliente()
    executor = executor or ExecutorDeTarefasEmThreads.do_ambiente(ambiente)
    resultados = {
        quantidade: medir(cliente, executor, entrada, quantidade, argumentos.execucoes)
        for quantidade in argumentos.experiencias
    }
    quantidade_dos_scores = argumentos.experiencias[0]
    fiel = medir(cliente, executor, entrada, quantidade_dos_scores, 1)[0]
    inventado = medir(cliente, executor, entrada, quantidade_dos_scores, 1, inventar_afirmacao=True)[0]

    print(f"Teto de concorrência: {ambiente.get('JOBSYNC_MAX_CHAMADAS_IA', 'padrão (6)')}\n")
    print(tabela_de_latencia(resultados))
    print(f"\nScores com {quantidade_dos_scores} experiências\n")
    print(tabela_de_scores(fiel, inventado))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
