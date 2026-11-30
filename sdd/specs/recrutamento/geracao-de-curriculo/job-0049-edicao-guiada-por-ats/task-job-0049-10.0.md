# Tarefa 10.0: E2E do fluxo completo e acessibilidade

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Cobre o fluxo de ponta a ponta com IA simulada.

<requirements>
- Link, edição aberta com nota, elucidar uma experiência, aplicar e ver a nota reavaliada.
- Sem etapa de perguntas antes da geração.
- Teclado e foco no diálogo de elucidação.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 10.1 Escrever o cenário Playwright.
- [ ] 10.2 Ajustar dados simulados.
- [ ] 10.3 Rodar a suíte e2e.

## Detalhes de Implementação

Techspec: "Testes de Serviço".

Complexidade: medium. Dependências: 8.0, 9.0.

## Critérios de Sucesso

- Link, edição aberta com nota, elucidar uma experiência, aplicar e ver a nota reavaliada.
- Sem etapa de perguntas antes da geração.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Playwright em `frontend/e2e`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/e2e/ (cenário novo)`
