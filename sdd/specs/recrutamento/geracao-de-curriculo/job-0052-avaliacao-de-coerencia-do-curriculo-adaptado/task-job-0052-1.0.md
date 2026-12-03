# Tarefa 1.0: Spike de medição: perguntas do Jev por seção com currículo real

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Medir a latência e a qualidade das rubricas do Jev por seção (resumo, experiência, competências e rascunho inteiro) com um currículo real, para validar a meta de latência e a paralelização antes de investir no restante. Mesmo espírito do spike do JOB-0051.

<requirements>
- Script de medição fora do código de produção, executável manualmente, que monta as seções de um perfil real e chama o `ClienteJev`.
- Medir o tempo por chamada e o tempo total com o teto de concorrência atual (`JOBSYNC_MAX_CHAMADAS_IA`).
- Registrar a latência p50 e p95 para currículos com 3 e 6 experiências e comparar com a meta de 15 s (p95).
- Registrar scores observados em um rascunho fiel e em um com afirmação inventada, para a calibração inicial do limite de atenção.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 1.1 Testes do cálculo de estatísticas (percentis) do script, se houver lógica própria (red).
- [x] 1.2 Implementar o script de medição (green).
- [ ] 1.3 Executar a medição manualmente e registrar o resultado na pasta da spec; atualizar as questões em aberto 1 e 3 da tech spec. (pendente de execução humana: exige TYPESAFE_API_KEY e rede para o host do Jev; resultado em `spike/resultado-spike-job-0052.md`)

## Detalhes de Implementação

Techspec: "Sequenciamento de Desenvolvimento" (etapa 1) e "Riscos Conhecidos". PRD: "Métricas de sucesso".

Complexidade: medium. Dependências: nenhuma.

## Critérios de Sucesso

- O script não altera dados nem persiste texto do currículo.
- O resultado fica registrado na pasta da spec, com data e configuração usada.
- A decisão sobre agrupar perguntas por chamada fica documentada.

## Testes da Tarefa

- [x] Testes de unidade do cálculo de estatísticas do script, se houver lógica própria.
- [ ] Execução manual registrada; não entra no CI.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/shared_kernel/adapters/cliente_jev_client.py`
- `src/jobsync/shared_kernel/adapters/executor_de_tarefas_em_threads.py`
- `src/jobsync/curriculo/adapters/avaliador_experiencia_jev_client.py`
- `src/jobsync/tests/avaliacao_analises/LEIA-ME.md`
- `sdd/specs/recrutamento/geracao-de-curriculo/job-0051-desempenho-adaptacao-curriculo-e-ats/` (modelo do spike)
