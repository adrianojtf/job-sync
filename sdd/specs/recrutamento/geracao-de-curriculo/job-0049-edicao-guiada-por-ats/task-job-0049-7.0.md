# Tarefa 7.0: Front: remover a etapa de perguntas, hook do ATS do rascunho e PainelAts

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

A geração abre direto a tela de edição, e a tela mostra nota, variação e achados do ATS sobre o texto atual.

<requirements>
- `gerarCurriculo` vai direto a `iniciarGeracao`, sem `lacunas.mutate`.
- `use-ats-do-rascunho`: debounce de 800 ms, uma requisição em voo, descarte de resposta atrasada e gatilhos por aplicação, saída de campo e botão.
- `PainelAts` mostra nota, nota anterior, inconclusiva e achados por situação.
- Falha do ATS não bloqueia a edição nem o PDF.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 7.1 Testes do hook, do painel e de `AjustarVagaPage` (red).
- [ ] 7.2 Implementar hook, painel e novo fluxo (green).
- [ ] 7.3 Refatorar, remover código morto de perguntas no front e rodar `npm test`.

## Detalhes de Implementação

Techspec: "Visão Geral dos Componentes" (front) e "Decisões Principais" (6). PRD: RF 1 a 7.

Complexidade: high. Dependências: 3.0.

## Critérios de Sucesso

- `gerarCurriculo` vai direto a `iniciarGeracao`, sem `lacunas.mutate`.
- `use-ats-do-rascunho`: debounce de 800 ms, uma requisição em voo, descarte de resposta atrasada e gatilhos por aplicação, saída de campo e botão.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Vitest de hook, painel, página e revisão.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/features/ajustar-vaga/AjustarVagaPage.tsx`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
- `frontend/src/features/ajustar-vaga/use-ats-do-rascunho.ts (novo)`
- `frontend/src/features/ajustar-vaga/PainelAts.tsx (novo)`
- `frontend/src/api/http-api-client.ts`
