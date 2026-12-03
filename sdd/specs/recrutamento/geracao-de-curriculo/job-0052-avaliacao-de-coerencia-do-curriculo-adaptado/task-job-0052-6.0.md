# Tarefa 6.0: Front: cliente da API, tipos e hook use-coerencia-do-rascunho

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Preparar a camada de dados do frontend: método `avaliarCoerencia`, tipos e o hook que controla o estado da avaliação, por analogia com `use-ats-do-rascunho.ts`.

<requirements>
- Método no `api-client.ts` e `http-api-client.ts`; tipos em `tipos.ts`; `schema.d.ts` atualizado a partir do OpenAPI.
- Hook com estados: sem avaliação, carregando, avaliada, erro e indisponível.
- Avaliação só por pedido explícito; lê o rascunho atual no momento do pedido.
- Edição de uma seção marca a avaliação como desatualizada.
- Guarda a nota anterior para mostrar a variação do score geral.
- Uma requisição em voo por vez.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 6.1 Vitest do hook e do cliente HTTP (red).
- [ ] 6.2 Implementar cliente, tipos e hook (green).
- [ ] 6.3 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Componentes" (frontend) e "Endpoints de API". PRD: RF2, RF3, RF9, RF10.

Complexidade: medium. Dependências: 5.0.

## Critérios de Sucesso

- Nenhuma avaliação dispara sem ação do usuário.
- Resultado desatualizado fica identificável.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Vitest de `use-coerencia-do-rascunho` e de `http-api-client`.
- [ ] Regressão: `npm test` do frontend.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/api/api-client.ts`
- `frontend/src/api/http-api-client.ts`
- `frontend/src/api/tipos.ts`
- `frontend/src/api/schema.d.ts`
- `frontend/src/features/ajustar-vaga/use-coerencia-do-rascunho.ts (novo)`
- `frontend/src/features/ajustar-vaga/use-ats-do-rascunho.ts` (modelo)
