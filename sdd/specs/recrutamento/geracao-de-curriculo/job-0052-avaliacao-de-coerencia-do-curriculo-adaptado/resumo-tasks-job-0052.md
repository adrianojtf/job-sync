# Resumo de Tarefas de Implementação da Avaliação de Coerência do Currículo Adaptado (JOB-0052)

## Tarefas

- [x] 1.0 Spike de medição: perguntas do Jev por seção com currículo real (script entregue e testado; medição e decisão pendentes de execução humana)
- [x] 2.0 Domínio: value objects, regra de sinalização, mapa de ações e casamento rascunho/perfil
- [x] 3.0 Porta AvaliadorCoerenciaPort e adapter AvaliadorCoerenciaJevClient
- [x] 4.0 Caso de uso AvaliarCoerenciaCurriculoAdaptado
- [x] 5.0 Endpoint POST /v1/curriculos/avaliacoes-coerencia
- [ ] 6.0 Front: cliente da API, tipos e hook use-coerencia-do-rascunho
- [ ] 7.0 Front: botão Avaliar e PainelCoerencia na tela de revisão
- [ ] 8.0 Gabaritos de avaliação, calibração do limite, E2E e verificação final

## Dependências

- Depende do JOB-0049 e do JOB-0051, já integrados (painel do ATS, `ExecutorDeTarefas`, `medir_etapa`).
- 1.0 e 2.0 não dependem de outra tarefa e podem andar em paralelo.
- 3.0 depende da 2.0; a 1.0 só refina as rubricas. 4.0 depende da 2.0 e da 3.0.
- 5.0 depende da 4.0. 6.0 depende da 5.0. 7.0 depende da 6.0. 8.0 depende da 7.0.

## Detalhamento

| # | Título | Complexidade | Dependências | Testes Principais |
|---|--------|--------------|--------------|-------------------|
| 1.0 | Spike de medição: perguntas do Jev por seção com currículo real | medium | nenhuma | Testes de unidade do cálculo de estatísticas do script, se houver lógica própria. |
| 2.0 | Domínio: value objects, regra de sinalização, mapa de ações e casamento rascunho/perfil | medium | nenhuma | Testes dos value objects, da sinalização, do mapa de ações e do casamento. |
| 3.0 | Porta AvaliadorCoerenciaPort e adapter AvaliadorCoerenciaJevClient | high | 2.0 (a 1.0 refina as rubricas) | Testes de `AvaliadorCoerenciaJevClient` (espelham `test_avaliador_experiencia_jev_client.py`). |
| 4.0 | Caso de uso AvaliarCoerenciaCurriculoAdaptado | medium | 2.0, 3.0 | Testes de `AvaliarCoerenciaCurriculoAdaptado`. |
| 5.0 | Endpoint POST /v1/curriculos/avaliacoes-coerencia | medium | 4.0 | Testes do router de avaliação de coerência. |
| 6.0 | Front: cliente da API, tipos e hook use-coerencia-do-rascunho | medium | 5.0 | Vitest de `use-coerencia-do-rascunho` e de `http-api-client`. |
| 7.0 | Front: botão Avaliar e PainelCoerencia na tela de revisão | high | 6.0 | Vitest de `PainelCoerencia` e de `RevisaoCurriculoAdaptado`. |
| 8.0 | Gabaritos de avaliação, calibração do limite, E2E e verificação final | medium | 7.0 | Playwright em `frontend/e2e`. |
