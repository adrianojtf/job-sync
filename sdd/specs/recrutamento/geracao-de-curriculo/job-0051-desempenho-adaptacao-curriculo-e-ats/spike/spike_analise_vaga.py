"""Spike da JOB-0051 (task 3.0): por que a análise da vaga leva 55 a 59 s?

Script fora do código de produção; nada em `src/` importa este arquivo. Compara variantes da chamada
`analisar_vaga` em tempo (mediana de várias execuções) e em qualidade (os requisitos extraídos são
iguais aos da linha de base?). Sem `OPENAI_API_KEY` ele não chama nada e avisa que a execução está
pendente.

Uso (com chave real, na raiz do projeto):

    PYTHONPATH=src python <este arquivo> files_examples/vaga-teste.txt files_examples/analise-da-aga.txt \\
        --execucoes 3 --modelo-alternativo <id-do-modelo>

As variantes (b) e (d) só valem se o modelo aceitar o parâmetro ou existir; uma variante que falha
é registrada como falha, sem interromper as outras.
"""
from __future__ import annotations

import argparse
import os
import statistics
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.vaga.adapters.job_description_analyzer_client import JobDescriptionAnalyzerClient
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort

PENDENTE = "PENDENTE de execução humana: defina OPENAI_API_KEY e rode o script. Nenhum número foi medido."

PROMPT_ENXUTO = """\
Extraia os requisitos da vaga. Responda só em JSON:
{"senioridade": "junior | pleno | senior | null", "requisitos": [{"nome": "string",
"categoria": "tecnologia | ferramenta | habilidade | metodologia | banco de dados | idioma | formacao | certificacao | soft skill | setor | outra",
"tipo": "explicito | implicito | ambiguidade", "origem": "descricao_vaga | interpretacao | desconhecida",
"trecho": "trecho curto", "secao_declarada": "requisitos | desejavel | responsabilidades | empresa | sem_secao",
"termo_de_nivel": "string | null", "anos_minimos": 0, "versao": null, "grupo": "string | null",
"grupo_aberto": false, "declarado_obrigatorio": false, "descritivo": false,
"ocorre_em_secoes_distintas": false}], "ambiguidade": ["string"]}
Não invente requisitos. Alternativas ("X ou Y") recebem o mesmo "grupo".
"""


@dataclass(frozen=True)
class Variante:
    nome: str
    descricao: str
    criar_analisador: Callable[[], JobDescriptionAnalyzerPort]


@dataclass
class Medicao:
    variante: str
    vaga: str
    tempos_s: list[float] = field(default_factory=list)
    requisitos: tuple[str, ...] = ()
    falha: str | None = None

    @property
    def mediana_s(self) -> float | None:
        return statistics.median(self.tempos_s) if self.tempos_s else None


class _ResponsesComParametros:
    def __init__(self, responses: Any, extras: dict[str, Any]) -> None:
        self._responses = responses
        self._extras = extras

    def create(self, **argumentos: Any) -> Any:
        return self._responses.create(**argumentos, **self._extras)


class SdkComParametros:
    """Repassa ao SDK parâmetros extras (ex.: esforço de raciocínio) sem mexer no cliente de produção."""

    def __init__(self, sdk: Any, extras: dict[str, Any]) -> None:
        self.responses = _ResponsesComParametros(sdk.responses, extras)


class ClienteComPromptEnxuto:
    """Troca o prompt de sistema pelo enxuto e repassa o resto ao cliente."""

    def __init__(self, cliente: Any, prompt_sistema: str = PROMPT_ENXUTO) -> None:
        self._cliente = cliente
        self._prompt_sistema = prompt_sistema

    def solicitar_json(self, prompt_sistema: str, prompt_usuario: str) -> dict:
        return self._cliente.solicitar_json(prompt_sistema=self._prompt_sistema, prompt_usuario=prompt_usuario)


def variantes_reais(modelo_alternativo: str | None, esforco: str = "low") -> list[Variante]:
    """Monta as quatro variantes com o SDK real; cada fábrica só cria o cliente quando é chamada."""

    def sdk() -> Any:
        return ClienteOpenAI()._cliente

    def base() -> JobDescriptionAnalyzerPort:
        return JobDescriptionAnalyzerClient(cliente_openai=ClienteOpenAI())

    def raciocinio_menor() -> JobDescriptionAnalyzerPort:
        cliente = ClienteOpenAI(cliente=SdkComParametros(sdk(), {"reasoning": {"effort": esforco}}))
        return JobDescriptionAnalyzerClient(cliente_openai=cliente)

    def prompt_enxuto() -> JobDescriptionAnalyzerPort:
        return JobDescriptionAnalyzerClient(cliente_openai=ClienteComPromptEnxuto(ClienteOpenAI()))

    variantes = [
        Variante("a_linha_de_base", "Como em produção", base),
        Variante("b_raciocinio_menor", f"reasoning.effort={esforco}, só se o modelo aceitar", raciocinio_menor),
        Variante("c_prompt_enxuto", "Prompt de sistema curto", prompt_enxuto),
    ]
    if modelo_alternativo:
        variantes.append(
            Variante(
                "d_outro_modelo",
                f"Modelo {modelo_alternativo}, só como medição",
                lambda: JobDescriptionAnalyzerClient(cliente_openai=ClienteOpenAI(modelo=modelo_alternativo)),
            )
        )
    return variantes


def medir(
    variante: Variante,
    vaga_nome: str,
    texto: str,
    execucoes: int,
    relogio: Callable[[], float] = time.perf_counter,
) -> Medicao:
    medicao = Medicao(variante.nome, vaga_nome)
    try:
        analisador = variante.criar_analisador()
        for _ in range(execucoes):
            inicio = relogio()
            analise = analisador.analisar(texto)
            medicao.tempos_s.append(relogio() - inicio)
            medicao.requisitos = tuple(sorted(r.nome for r in analise.requisitos))
    except Exception as erro:
        medicao.falha = type(erro).__name__
    return medicao


def diferenca_de_requisitos(base: Sequence[str], outra: Sequence[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Devolve (que a variante perdeu, que a variante acrescentou) em relação à linha de base."""
    base_norm = {nome.casefold(): nome for nome in base}
    outra_norm = {nome.casefold(): nome for nome in outra}
    perdidos = tuple(sorted(base_norm[chave] for chave in base_norm.keys() - outra_norm.keys()))
    acrescentados = tuple(sorted(outra_norm[chave] for chave in outra_norm.keys() - base_norm.keys()))
    return perdidos, acrescentados


def executar(
    variantes: Sequence[Variante],
    vagas: dict[str, str],
    execucoes: int,
    relogio: Callable[[], float] = time.perf_counter,
) -> list[Medicao]:
    return [
        medir(variante, nome, texto, execucoes, relogio)
        for nome, texto in vagas.items()
        for variante in variantes
    ]


def tabela_em_markdown(medicoes: Sequence[Medicao]) -> str:
    base_por_vaga = {m.vaga: m for m in medicoes if m.variante.startswith("a_") and m.falha is None}
    linhas = [
        "| Vaga | Variante | Mediana (s) | Requisitos | Perdidos x base | Acrescentados x base |",
        "|---|---|---|---|---|---|",
    ]
    for medicao in medicoes:
        if medicao.falha is not None:
            linhas.append(f"| {medicao.vaga} | {medicao.variante} | falhou: {medicao.falha} | - | - | - |")
            continue
        base = base_por_vaga.get(medicao.vaga)
        perdidos, acrescentados = diferenca_de_requisitos(base.requisitos, medicao.requisitos) if base else ((), ())
        linhas.append(
            f"| {medicao.vaga} | {medicao.variante} | {medicao.mediana_s:.1f} | {len(medicao.requisitos)} "
            f"| {', '.join(perdidos) or '-'} | {', '.join(acrescentados) or '-'} |"
        )
    return "\n".join(linhas)


def principal(argv: Sequence[str] | None = None, ambiente: dict[str, str] | None = None) -> int:
    analisador_de_argumentos = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analisador_de_argumentos.add_argument("vagas", nargs="+", type=Path, help="Arquivos de texto com vagas")
    analisador_de_argumentos.add_argument("--execucoes", type=int, default=3)
    analisador_de_argumentos.add_argument("--modelo-alternativo", default=None)
    argumentos = analisador_de_argumentos.parse_args(argv)

    if not (ambiente if ambiente is not None else os.environ).get("OPENAI_API_KEY"):
        print(PENDENTE)
        return 0

    vagas = {caminho.name: caminho.read_text(encoding="utf-8") for caminho in argumentos.vagas}
    medicoes = executar(variantes_reais(argumentos.modelo_alternativo), vagas, argumentos.execucoes)
    print(tabela_em_markdown(medicoes))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
