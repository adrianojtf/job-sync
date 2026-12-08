"""Trechos de prompt comuns aos adapters de IA que recebem um ContextoVaga."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from jobsync.curriculo.domain.contexto_vaga import ContextoVaga


def linha_cargo_alvo(contexto: ContextoVaga) -> str:
    """Linha com o cargo-alvo, seguida de linha em branco; vazia quando não há cargo-alvo."""
    if not contexto.cargo_alvo:
        return ""
    return f"Cargo-alvo (título da vaga): {contexto.cargo_alvo}\n\n"


REGRA_RESPONSABILIDADES_IMPLICITAS = (
    "Se a vaga pedir uma responsabilidade essencial da vaga que seja comum ao cargo desta "
    "experiência (ex.: code review para um desenvolvedor, gestão de backlog para um PO) e ela "
    "não estiver no texto, cite-a em uma conquista ou no contexto. Não cite responsabilidades "
    "atípicas para o cargo exercido e não invente métricas para elas."
)
"""Regra genérica (JOB-0037): o que é implícito ao cargo exercido pode aparecer no currículo."""


REGRA_RESUMO_ADERENTE_A_VAGA = (
    "Reescreva o resumo profissional em até 3 parágrafos curtos, separados por uma linha em branco, "
    "cada um com até 3 frases e até 60 palavras, na mesma voz do resumo original. Apresente o candidato na linha do cargo-alvo, com a atuação "
    "típica desse cargo que o histórico do candidato sustenta, sem declarar como título um cargo "
    "que ele não exerceu. Escolha no máximo 3 temas centrais da vaga e escreva-os como ações do "
    "candidato, com frases próprias: não copie trechos da vaga, não faça listas de termos, não use "
    "ponto e vírgula e não fale da vaga nem da oportunidade. Omita o tema que o histórico não "
    "sustenta. Mantenha-se fiel aos fatos originais: não invente anos de experiência, cargos, "
    "empresas, tecnologias, práticas nem métricas, exceto as tecnologias equivalentes indicadas "
    "nesta instrução. Cite no máximo uma métrica, só se ela estiver no histórico do "
    "candidato, e não a copie de um cargo: o resumo apresenta o candidato, não repete o que "
    "os cargos já dizem."
)
"""Regra do resumo (JOB-0040): curto, no eixo do cargo-alvo, sem copiar a vaga nem inventar fatos.

Até 3 parágrafos curtos: o limite de 60 palavras e 3 frases vale para cada parágrafo.
"""


REGRA_SEM_METRICA_INVENTADA = (
    "Nunca invente nem estime métrica, volume ou número que o texto de origem não traga: sem número "
    "no original, escreva a conquista pelo resultado qualitativo que o texto sustenta."
)
"""RF6 (JOB-0053): o sistema nunca propõe número que o usuário não informou."""

REGRA_DE_VOZ_E_TEMPO = (
    "Escreva todas as frases na mesma voz: verbo de ação no início e sem sujeito explícito (sem "
    "\"eu\", \"nós\" nem \"o candidato\"). Use o tempo presente na experiência atual e o passado "
    "na experiência encerrada."
)
"""RF19 (JOB-0053): voz e tempo uniformes em todo o currículo."""

REGRA_SKILLS_DO_PERFIL = (
    "Liste somente as skills que o texto da experiência cita ou que já estão cadastradas nela; "
    "não acrescente nenhuma da vaga."
)
"""RF4 (JOB-0053): skill da vaga sem evidência nunca entra."""


def bloco_outros_cargos_da_empresa(outros_cargos: tuple[str, ...]) -> str:
    """Resumo dos outros cargos do candidato na mesma empresa, para diferenciar o escopo (RF8)."""
    if not outros_cargos:
        return ""
    linhas = "\n".join(f"- {cargo}" for cargo in outros_cargos)
    return (
        "\n\nOutros cargos na mesma empresa (não repita o que eles já cobrem):\n"
        f"{linhas}\n"
        "Diferencie o escopo desta experiência do escopo dos outros cargos."
    )


REGRA_SELECAO_DE_CONQUISTAS = (
    "Há conquistas cadastradas pelo usuário para esta experiência. Escolha de 3 a 5 delas, as mais "
    "aderentes à vaga e ao cargo-alvo, com a mais relevante primeiro. "
    "Reescreva a redação para adequar o vocabulário à vaga, sem acrescentar fato, número, "
    "resultado, tecnologia ou prática que a conquista não tenha; nunca proponha número novo. "
    "Se houver menos de 3 conquistas cadastradas, use todas e complete as demais a "
    "partir da descrição original. Se nenhuma se relacionar com a vaga, escolha as 3 mais próximas, sem "
    "forçar uma relação inexistente."
)
"""Regra da seleção (JOB-0042): escolhe de 3 a 5 conquistas do banco sem acrescentar fato."""


LIMITE_DE_CONQUISTAS_NO_RESUMO = 15
"""Teto das conquistas enviadas ao resumo (as primeiras, das experiências mais recentes)."""


def bloco_curriculo_atual(contexto: ContextoVaga, anonimizar: Callable[[str], str]) -> str:
    """Experiências e competências como estão na revisão, base para refazer o resumo; vazio sem elas."""
    if not contexto.tem_curriculo_atual:
        return ""
    partes = [
        "Atualize o resumo atual para refletir o currículo abaixo, que o candidato já revisou: "
        "mantenha o que continua verdadeiro, ajuste o que mudou e cite as conquistas, tecnologias e "
        "competências que aparecem nele. Use só estes fatos: não acrescente fato, tecnologia nem "
        "métrica que não esteja neles."
    ]
    if contexto.experiencias_atuais:
        # Sem o período: o resumo não declara anos, e o anonimizador confunde "(2020 - 2024)" com telefone.
        experiencias = "\n\n".join(
            replace(experiencia, periodo="").para_texto(contexto.idioma_alvo)
            for experiencia in contexto.experiencias_atuais
        )
        partes.append(f"Experiências atuais do currículo:\n{experiencias}")
    if contexto.competencias_atuais:
        competencias = "\n".join(categoria.para_linha() for categoria in contexto.competencias_atuais)
        partes.append(f"Competências atuais do currículo:\n{competencias}")
    return anonimizar("\n\n".join(partes)) + "\n\n"


def bloco_conquistas_do_historico(contexto: ContextoVaga) -> str:
    """Conquistas aprovadas do candidato como base de fatos do resumo (JOB-0043); vazio sem elas."""
    conquistas = contexto.conquistas_do_historico[:LIMITE_DE_CONQUISTAS_NO_RESUMO]
    if not conquistas:
        return ""
    lista = "\n".join(f"- {conquista}" for conquista in conquistas)
    return (
        "Conquistas do histórico do candidato (o histórico sustenta estes fatos; use-os como base dos "
        "temas do resumo, não copie as conquistas e não acrescente fato além delas):\n"
        f"{lista}\n\n"
    )
