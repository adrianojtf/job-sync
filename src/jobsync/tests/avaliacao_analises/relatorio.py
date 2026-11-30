"""Relatório em Markdown da medição das análises de vaga."""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from jobsync.tests.avaliacao_analises.medidor import ResultadoDoCaso


def _texto(valor: object) -> str:
    return "n/d" if valor is None else str(valor)


def gerar_relatorio(
    resultados: Sequence[ResultadoDoCaso], data: date, observacao: str | None = None
) -> str:
    linhas = [
        f"# Medição das análises de vaga — {data.isoformat()}",
        "",
        *([observacao, ""] if observacao else []),
        "| Caso | Anotação | Nota atual | Nota nova | Variação | Concordância de importância | Falsos positivos | Falsos negativos | Consistência | Latência média (s) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in resultados:
        concordancia = _texto(r.concordancia.percentual)
        if r.concordancia.percentual is not None:
            concordancia += "%"
        linhas.append(
            f"| {r.caso} | {r.status_anotacao} | {r.nota_atual} | {_texto(r.nota_nova)} | "
            f"{_texto(r.variacao_da_nota)} | {concordancia} | {len(r.erros.falsos_positivos)} | "
            f"{len(r.erros.falsos_negativos)} | {_texto(r.consistencia)} | {r.latencia_media_s} |"
        )
    independentes = [r for r in resultados if r.entra_na_concordancia and r.concordancia.comparaveis]
    linhas += ["", "## Concordância agregada (casos independentes)", ""]
    if independentes:
        comparaveis = sum(r.concordancia.comparaveis for r in independentes)
        iguais = sum(r.concordancia.iguais for r in independentes)
        linhas.append(f"{iguais} de {comparaveis} requisitos ({round(100 * iguais / comparaveis, 1)}%). Meta do PRD: 85%.")
    else:
        linhas.append("Sem importância extraída nos casos independentes (linha de base).")
    linhas += ["", "## Erros de casamento", ""]
    for r in resultados:
        if r.erros.falsos_positivos or r.erros.falsos_negativos or r.erros.cobertos_por_grupo:
            linhas.append(
                f"- Caso {r.caso}: falsos positivos {list(r.erros.falsos_positivos)}; "
                f"falsos negativos {list(r.erros.falsos_negativos)}; "
                f"cobertos por grupo {list(r.erros.cobertos_por_grupo)}"
            )
    return "\n".join(linhas) + "\n"
