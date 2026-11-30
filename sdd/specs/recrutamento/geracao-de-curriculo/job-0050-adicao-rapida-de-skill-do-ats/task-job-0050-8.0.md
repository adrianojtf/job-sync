# Tarefa 8.0: E2E: dublê da nova porta, fluxo completo, lacuna real e acessibilidade

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Cobre o fluxo de ponta a ponta com a IA simulada.

<requirements>
- Dublê de `EncaixadorDeSkillPort` no app de e2e.
- Fluxo: clicar no "+", marcar a experiência, ver o antes e o depois, aceitar, aplicar e ver a nota reavaliada e o perfil gravado.
- Lacuna real exige a confirmação; sem ela nada é aplicado.
- Sem violações graves do axe e foco devolvido ao "+".
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 8.1 Escrever o dublê e os cenários Playwright.
- [x] 8.2 Ajustar os dados simulados.
- [x] 8.3 Rodar a suíte e2e completa.

## Detalhes de Implementação

Techspec: "Testes de Serviço".

Complexidade: medium. Dependências: 7.0.

## Critérios de Sucesso

- Dublê de `EncaixadorDeSkillPort` no app de e2e.
- Fluxo: clicar no "+", marcar a experiência, ver o antes e o depois, aceitar, aplicar e ver a nota reavaliada e o perfil gravado.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Playwright em `frontend/e2e`.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/tests/e2e/app_e2e.py`
- `frontend/e2e/ (cenário novo)`
