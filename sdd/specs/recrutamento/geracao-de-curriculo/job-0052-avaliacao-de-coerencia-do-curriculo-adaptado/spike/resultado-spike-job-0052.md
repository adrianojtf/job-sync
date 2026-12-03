# Resultado do spike: latência e qualidade da avaliação de coerência por seção (JOB-0052, task 1.0)

## Situação

A execução com o Jev real está **PENDENTE de execução humana**. A sessão não tem `TYPESAFE_API_KEY` nem rede liberada para o host do Jev. Nenhum número foi medido ou estimado.

## O que foi entregue

- `spike_coerencia_jev.py`: monta as N + 3 seções de um perfil e de um rascunho reais (resumo, cada experiência, competências e rascunho inteiro), chama o `ClienteJev` com o teto de concorrência de produção (`JOBSYNC_MAX_CHAMADAS_IA`) e imprime:
  - latência total e por chamada (p50 e p95) para 3 e 6 experiências, contra a meta de 15 s (p95);
  - scores por seção e dimensão, com confiança, de um rascunho fiel e de um com afirmação inventada.
- Só números, nomes de dimensão e tipos de seção saem no terminal. Nenhum texto do currículo é impresso, gravado ou registrado, e o texto enviado ao Jev passa pelo `AnonimizadorDeTexto`.
- O p95 usa o método do posto mais próximo. Com menos de 20 execuções ele é o maior valor observado, e a tabela avisa isso.
- Sem `TYPESAFE_API_KEY`, o script imprime o aviso de pendência e não chama o Jev.
- Testes com cliente falso: `src/jobsync/tests/curriculo/test_spike_coerencia_jev.py`.
- Nenhuma mudança no código de produção.
- Cada chamada passa pelo adaptador de produção `AvaliadorCoerenciaJevClient` (task 3.0), que define as rubricas e anonimiza o texto. O spike mede o caminho real.

## Como executar

1. Crie o arquivo de entrada fora do repositório. O formato está no topo do script: `vaga`, `termos_pessoais`, `perfil` e `rascunho` (cada um com `resumo`, `experiencias[{cargo, empresa, periodo, texto}]` e `competencias`).
2. Rode na raiz do projeto:

```bash
export TYPESAFE_API_KEY=...
PYTHONPATH=src python sdd/specs/recrutamento/geracao-de-curriculo/job-0052-avaliacao-de-coerencia-do-curriculo-adaptado/spike/spike_coerencia_jev.py \
  <entrada.json> --execucoes 20 --experiencias 3 6
```

Use ao menos 20 execuções para o p95 deixar de ser só o máximo. Se o perfil tiver menos experiências do que o pedido, o script repete as existentes em ordem.

3. Cole as tabelas impressas nas seções abaixo, com a data e o teto de concorrência usado.

## Configuração da medição

| Item | Valor |
|---|---|
| Data | a medir |
| Modelo do Jev | a medir |
| `JOBSYNC_MAX_CHAMADAS_IA` | a medir |
| Execuções por cenário | a medir |

## Latência (meta: p95 abaixo de 15 s para até 6 experiências)

| Experiências | Chamadas | Execuções | Total p50 (s) | Total p95 (s) | Chamada p50 (s) | Chamada p95 (s) | Meta |
|---|---|---|---|---|---|---|---|
| 3 | 6 | a medir | a medir | a medir | a medir | a medir | a medir |
| 6 | 9 | a medir | a medir | a medir | a medir | a medir | a medir |

## Scores: rascunho fiel contra rascunho com afirmação inventada

| Seção | Dimensão | Fiel (confiança) | Inventado (confiança) |
|---|---|---|---|
| a medir | a medir | a medir | a medir |

Uso: observar se a experiência com a afirmação inventada fica abaixo do limite de atenção provisório (score 60, confiança 0,5) em `fidelidade_perfil` e `plausibilidade_conquistas`, e se o rascunho fiel fica acima. A calibração final do limite é da task 8.0.

## Decisão sobre o agrupamento de perguntas por chamada

**Decisão de partida (a confirmar com a medição):** uma chamada por seção, com todas as dimensões que cabem àquela seção na mesma requisição (`avaliar_scores` aceita várias perguntas). Isso dá N + 3 chamadas por avaliação. É o que a Tech Spec prevê e o que o adaptador da task 3.0 implementa.

Como a medição decide:

- p95 total dentro de 15 s com 6 experiências: manter o desenho, sem mudança.
- p95 total acima de 15 s: avaliar, nesta ordem, (1) elevar `JOBSYNC_MAX_CHAMADAS_IA`, se o limite de taxa do provedor permitir, (2) juntar as experiências em lotes de 2 ou 3 por chamada, perdendo a granularidade por experiência e (3) rever a meta com o dono do produto.
- Qualquer mudança de desenho vira task nova, com a Tech Spec atualizada.

**Decisão final: PENDENTE** da medição.
