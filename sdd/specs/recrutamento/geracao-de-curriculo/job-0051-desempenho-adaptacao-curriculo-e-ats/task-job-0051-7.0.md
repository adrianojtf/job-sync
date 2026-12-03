# Tarefa 7.0: Front: chamar a pré-análise ao carregar a vaga

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

A tela de ajuste dispara a pré-análise uma vez por vaga, sem bloquear a tela e ignorando erros.

<requirements>
- Novo método no `ApiClient` e no cliente HTTP (`frontend/src/api/`), com os tipos gerados do contrato (`frontend/scripts/gerar-tipos.mjs`) e `schema.d.ts` atualizados.
- `AjustarVagaPage` chama a pré-análise ao carregar a descrição, junto da avaliação existente, no máximo uma vez por descrição.
- Erro, lentidão ou `429` não mostram nada ao candidato nem bloqueiam a adaptação.
- Sem mudança visual.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [ ] 7.1 Testes vermelhos (Vitest): chamada única por vaga; erro ignorado; adaptação não depende da pré-análise; `http-api-client`.
- [ ] 7.2 Implementar cliente, tipos e a chamada na página (green).
- [ ] 7.3 Refatorar, rodar Vitest, lint e typecheck do frontend.

## Detalhes de Implementação

Techspec: "Componentes" (frontend) e "Abordagem de Testes" (Frontend). PRD: RF10, RF11.

Complexidade: low. Dependências: 6.0.

## Critérios de Sucesso

- Uma única chamada de pré-análise por vaga carregada.
- Os testes e2e existentes continuam passando sem edição (dublês podem ganhar a nova rota).

## Testes da Tarefa

- [ ] Vitest de `AjustarVagaPage` e `http-api-client`.
- [ ] Regressão: suíte de frontend (`npm test`) e lint.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/api/api-client.ts`
- `frontend/src/api/http-api-client.ts`
- `frontend/src/api/schema.d.ts`
- `frontend/src/features/ajustar-vaga/AjustarVagaPage.tsx`
- `frontend/src/features/ajustar-vaga/use-ajustar-vaga.ts`
- `frontend/e2e/apoio.ts`
