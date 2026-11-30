# Tarefa 8.0: Front: ElucidarEMelhorar no resumo, nas experiências e nas competências

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Botão por seção que pergunta o que falta, redige o texto, permite editar e melhorar e aplica no campo certo.

<requirements>
- Destino sugerido editável antes de aplicar; cada item aplicado ou descartado em separado.
- Responsabilidade por padrão, com pergunta opcional de conquista mensurável.
- "Melhorar" sobre a edição reaproveita `SugestaoIA`.
- Skill proposta só entra com confirmação.
- Com a configuração ligada, o conteúdo aprovado é gravado no perfil; o ATS é reavaliado após aplicar.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 8.1 Testes do componente e do hook de elucidação (red).
- [x] 8.2 Implementar o componente e a integração na revisão (green).
- [x] 8.3 Refatorar e rodar `npm test`.

## Detalhes de Implementação

Techspec: "Design de Implementação" e "Decisões Principais". PRD: RF 11 a 22.

Complexidade: high. Dependências: 5.0, 6.0, 7.0.

## Critérios de Sucesso

- Destino sugerido editável antes de aplicar; cada item aplicado ou descartado em separado.
- Responsabilidade por padrão, com pergunta opcional de conquista mensurável.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Vitest de `ElucidarEMelhorar`, `use-elucidacao` e `RevisaoCurriculoAdaptado`.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/features/ajustar-vaga/ElucidarEMelhorar.tsx (novo)`
- `frontend/src/features/ajustar-vaga/use-elucidacao.ts (novo)`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
- `frontend/src/shared/formulario-curriculo/SugestaoIA.tsx`
