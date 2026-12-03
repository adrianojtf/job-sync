# Resumo de Tarefas de Implementação do Desempenho da Adaptação de Currículo e do ATS (JOB-0051)

## Tarefas

- [x] 1.0 Cache da análise da vaga: AnalisadorDeVagaComCache (Decorator)
- [x] 2.0 Composição: singletons de processo, timeouts do cliente OpenAI e logging central
- [x] 3.0 Spike: investigar os 55 s da análise da vaga (script entregue e testado; medição e decisão pendentes de execução humana)
- [x] 4.0 Executor de tarefas: porta, ExecutorSequencial e adapter em threads com teto global
- [x] 5.0 Paralelizar a adaptação do currículo em ondas
- [x] 6.0 Pré-análise da vaga: caso de uso PreAnalisarVaga e endpoint POST /v1/vagas/pre-analises
- [x] 7.0 Front: chamar a pré-análise ao carregar a vaga
- [x] 8.0 Sugestões de ATS em lotes paralelos
- [x] 9.0 Verificação final: metas, regressão e registro dos resultados (medições com chaves reais pendentes de execução humana)

## Dependências

- 1.0, 3.0 e 4.0 não dependem de outra tarefa e podem andar em paralelo.
- 2.0 depende da 1.0. 5.0 e 8.0 dependem da 4.0.
- 6.0 depende da 1.0 e da 2.0. 7.0 depende da 6.0.
- 9.0 depende da 5.0, 7.0 e 8.0 (e da 3.0 para registrar o resultado do spike).
- Ordem sugerida: 1.0, 2.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, com o spike 3.0 em qualquer momento (ganho esperado alto e incerto).
- Maior retorno com menor risco: 1.0 e 2.0 (eliminam os ~59 s repetidos do ATS).

## Detalhamento

| # | Título | Complexidade | Dependências | Testes Principais |
|---|--------|--------------|--------------|-------------------|
| 1.0 | Cache da análise da vaga: AnalisadorDeVagaComCache (Decorator) | medium | nenhuma | Testes de `AnalisadorDeVagaComCache` em `src/jobsync/tests/vaga/` |
| 2.0 | Composição: singletons de processo, timeouts do cliente OpenAI e logging central | medium | 1.0 | Testes de `ClienteOpenAI` e de `dependencies` |
| 3.0 | Spike: investigar os 55 s da análise da vaga | medium | nenhuma (roda em paralelo) | Teste do script com cliente falso |
| 4.0 | Executor de tarefas: porta, ExecutorSequencial e adapter em threads com teto global | medium | nenhuma | Testes do executor sequencial e do executor em threads |
| 5.0 | Paralelizar a adaptação do currículo em ondas | high | 4.0 | Testes de `AdaptarCurriculoParaVaga` (sequencial e em paralelo) |
| 6.0 | Pré-análise da vaga: caso de uso PreAnalisarVaga e endpoint POST /v1/vagas/pre-analises | medium | 1.0, 2.0 | Testes de `PreAnalisarVaga` e do router de vaga (`tests/entrypoints/api/test_routers.py`) |
| 7.0 | Front: chamar a pré-análise ao carregar a vaga | low | 6.0 | Vitest de `AjustarVagaPage` e `http-api-client` |
| 8.0 | Sugestões de ATS em lotes paralelos | high | 4.0 | Testes de `GerarSugestoesAtsClient` (lotes) |
| 9.0 | Verificação final: metas, regressão e registro dos resultados | medium | 5.0, 7.0, 8.0 (e 3.0 para o registro do spike) | Suíte completa de backend e frontend |
