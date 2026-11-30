# Tarefa 6.0: Front: cliente de API, tipos, regra pura de aplicação e indice-no-perfil

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Base do front: chamadas da API, a regra que aplica a skill e as reescritas ao formulário e o utilitário que localiza a experiência no perfil.

<requirements>
- Métodos novos no `ApiClient` e no `HttpApiClient`, com testes.
- `aplicarAdicaoDeSkill`: skill nas tecnologias gerais e nas experiências marcadas sem repetir, substituição por texto e original não encontrado ignorado.
- `indice-no-perfil.ts` extraído de `ElucidarEMelhorar.tsx`, que passa a usá-lo, sem mudar o comportamento.
- `schema.d.ts` regenerado, com o texto do 422 como "Unprocessable Entity" para o CI não divergir.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 6.1 Testes da regra pura, do utilitário e do cliente (red).
- [ ] 6.2 Implementar e refatorar `ElucidarEMelhorar` (green).
- [ ] 6.3 Regenerar tipos, rodar `tsc`, ESLint e `npm test`.

## Detalhes de Implementação

Techspec: "Visão Geral dos Componentes" (front) e "Fluxo de dados". PRD: RF 14 a 17.

Complexidade: medium. Dependências: 3.0, 5.0.

## Critérios de Sucesso

- Métodos novos no `ApiClient` e no `HttpApiClient`, com testes.
- `aplicarAdicaoDeSkill`: skill nas tecnologias gerais e nas experiências marcadas sem repetir, substituição por texto e original não encontrado ignorado.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Vitest de `aplicar-adicao-de-skill`, `indice-no-perfil` e `http-api-client`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/features/ajustar-vaga/aplicar-adicao-de-skill.ts (novo)`
- `frontend/src/features/ajustar-vaga/indice-no-perfil.ts (novo)`
- `frontend/src/features/ajustar-vaga/ElucidarEMelhorar.tsx`
- `frontend/src/api/api-client.ts`
- `frontend/src/api/http-api-client.ts`
- `frontend/src/api/tipos.ts`
- `frontend/src/api/schema.d.ts`
