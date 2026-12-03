# Resultado da JOB-0051: desempenho da adaptação de currículo e da análise ATS

## Resumo

Todas as tasks de código estão entregues, com um commit por task. As medições com a IA real **não foram feitas**: a sessão não tinha `OPENAI_API_KEY` nem a chave do Jev. Nenhum tempo "depois" foi medido ou estimado neste documento.

## Regressão (comparada com a linha de base)

| Suíte | Linha de base (`main`) | Agora | Falhas novas |
|---|---|---|---|
| Backend (`pytest`, com PostgreSQL) | 2971 passam, 0 falham | 3151 passam, 2 pulados, 0 falham | 0 |
| `lint-imports` | 3 contratos mantidos | 3 contratos mantidos | 0 |
| Frontend (Vitest) | 835 passam | 847 passam | 0 |
| Frontend (ESLint, Prettier, `tsc --noEmit`) | limpos | limpos | 0 |
| e2e (Playwright) | 7 falhas já presentes na `main` | 70 passam, 7 falham (as mesmas 7 da `main`) | 0 |

Os 2 testes pulados do backend não exigem ação.

As 7 falhas do e2e estão em `acessibilidade.spec.ts` (2), `edicao-guiada-ats.spec.ts` (2) e `fluxos.spec.ts` (3). Elas já falhavam na `main` antes desta entrega e não têm relação com a JOB-0051.

## Metas do PRD

| Indicador | Hoje (PRD) | Meta | Medido depois |
|---|---|---|---|
| Adaptação, com a análise da vaga já pronta | 120 s | até 30 s | PENDENTE de execução humana |
| Adaptação, primeira vez numa vaga nova | 120 s | até 75 s | PENDENTE de execução humana |
| Análise ATS, com a análise da vaga já pronta | 84 s | até 25 s | PENDENTE de execução humana |
| Análise ATS, com sugestões em lotes | 84 s | até 12 s | PENDENTE de execução humana |
| Repetição da análise de uma mesma vaga | 55 a 59 s | 0 s | PENDENTE de execução humana |

Também pendentes de medição real: proporção de `cache=hit` (`etapa=cache_analise_vaga cache=hit|miss|espera`) e concorrência observada (`etapa=chamada_openai`, com o nome da thread no log).

Como medir: suba a API com as chaves reais, rode o fluxo (adaptação e ATS) duas vezes para a mesma vaga e filtre o logger `jobsync.medicao` por `etapa=adaptar_curriculo`, `etapa=analisar_ats_vaga`, `etapa=gerar_sugestoes_ats` e `etapa=cache_analise_vaga`.

## O que foi entregue

| Task | Entrega |
|---|---|
| 1.0 | `AnalisadorDeVagaComCache` (validade de 1200 s, 128 vagas, uma chamada por chave) |
| 2.0 | Singletons por processo (clientes OpenAI e Jev, analisador), timeout e retries do cliente OpenAI, log central |
| 3.0 | Script do spike e testes com cliente falso; medição e decisão pendentes |
| 4.0 | Porta `ExecutorDeTarefas`, `ExecutorSequencial` e adapter em threads com teto global (`JOBSYNC_MAX_CHAMADAS_IA=6`) |
| 5.0 | Adaptação do currículo em ondas paralelas |
| 6.0 | `POST /v1/vagas/pre-analises` (202, em segundo plano) |
| 7.0 | Tela de ajuste pré-analisa a vaga (mínimo de 200 caracteres, debounce de 800 ms) |
| 8.0 | Sugestões de ATS em lotes de 7 acima de 8 requisitos faltantes; `ATS_SUGESTOES_TAMANHO_LOTE=0` desliga |

## Decisões de projeto tomadas durante a execução

- Seguidores de uma análise de vaga que falha recebem o mesmo erro e nada é guardado.
- O limitador da pré-análise é separado do da leitura de vaga, mas usa os mesmos limites (`VAGA_LEITURA_LIMITE_*`). O 429 é decidido de forma síncrona no router.
- Só os adapters de OpenAI dos fluxos de adaptação e de ATS usam o cliente compartilhado. Os demais (lacunas, redator etc.) continuam criando o seu.
- Nas sugestões de ATS, o construtor tem padrão conservador (`tamanho_lote=0`); a composição aplica 7 e 8 a partir do ambiente.
- Falha de um lote falha o conjunto com o mesmo erro de hoje.

Nenhuma decisão mudou o que o PRD e a Tech Spec dizem, então os dois não foram alterados.

## Pendências (execução humana)

1. Medir as metas acima com chaves reais.
2. Spike dos 55 s: rodar `spike/spike_analise_vaga.py` e registrar a decisão em `spike/resultado-spike-job-0051.md`.
3. Validação lado a lado dos lotes de ATS em `resultado-validacao-lotes-job-0051.md`.

## Questões em aberto do PRD que dependem de você

1. Código Jira real (usei `JOB-0051`).
2. As metas de tempo estão certas, ou o negócio exige outras?
3. Limite de 128 vagas no cache: serve?
4. Limite de taxa contratado na OpenAI e no Jev. O teto de 6 chamadas foi aceito sem conhecê-lo.
5. Haverá vários processos? Se sim, o cache em memória por processo não basta e o cache compartilhado vira requisito.
6. A primeira adaptação de uma vaga nova em até 75 s é aceitável, ou depende do resultado do spike?
