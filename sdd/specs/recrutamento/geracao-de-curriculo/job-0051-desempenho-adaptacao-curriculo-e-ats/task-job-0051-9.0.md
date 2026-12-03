# Tarefa 9.0: Verificação final: metas, regressão e registro dos resultados

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Fecha a JOB-0051: confere as metas do PRD com as linhas de medição, roda toda a regressão e registra o resultado.

<requirements>
- Regressão completa: suíte backend, `lint-imports`, Vitest, lint e typecheck do frontend, e2e (Playwright) se o ambiente permitir.
- Com chaves reais, rodar o fluxo (adaptação e ATS) e comparar `etapa=adaptar_curriculo` e `etapa=analisar_ats_vaga` com a tabela de metas do PRD; sem chaves, marcar como pendente, sem inventar números.
- Registrar em `resultado-job-0051.md`: tempos antes e depois, proporção de `cache=hit`, concorrência observada, pendências e decisão do spike.
- Marcar todas as tasks do resumo, confirmar as questões em aberto do PRD que ainda dependem do usuário e listar o que ficou pendente.
- Atualizar o PRD e a Tech Spec se alguma decisão mudou durante a execução.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [x] 9.1 Rodar a regressão completa e comparar com a linha de base.
- [ ] 9.2 Medir com chaves reais, se houver, e registrar a tabela de metas. (pendente de execução humana: exige as chaves da OpenAI e do Jev)
- [x] 9.3 Escrever `resultado-job-0051.md` e fechar o resumo de tasks.

## Detalhes de Implementação

PRD: "Objetivos" (metas de tempo) e "Questões em Aberto". Techspec: "Monitoramento e Observabilidade".

Complexidade: medium. Dependências: 5.0, 7.0, 8.0 (e 3.0 para o registro do spike).

## Critérios de Sucesso

- Todas as suítes iguais ou melhores que a linha de base.
- Resultado documentado, com pendências explícitas.

## Testes da Tarefa

- [x] Suíte completa de backend e frontend.
- [x] `lint-imports`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `sdd/specs/recrutamento/geracao-de-curriculo/job-0051-desempenho-adaptacao-curriculo-e-ats/resultado-job-0051.md (novo)`
- `sdd/specs/recrutamento/geracao-de-curriculo/job-0051-desempenho-adaptacao-curriculo-e-ats/resumo-tasks-job-0051.md`
