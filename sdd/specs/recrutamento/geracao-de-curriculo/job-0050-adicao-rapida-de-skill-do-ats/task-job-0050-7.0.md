# Tarefa 7.0: Front: botão "+" no PainelAts e AdicionarSkillModal

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

O painel do ATS ganha o "+" nos pontos de skill, e o modal guia a seleção das experiências, a confirmação e a prévia do antes e depois.

<requirements>
- "+" com nome acessível "Adicionar [skill] ao currículo", só nos pontos de destino skill.
- Ajuste de redação: a experiência apontada vem marcada. Lacuna real: nenhuma vem marcada e a confirmação é obrigatória para aplicar.
- Prévia por experiência, com aceitar e recusar; as propostas começam recusadas.
- IA indisponível ou sem encaixe: aplica só a skill e avisa.
- Gravação no perfil quando ligada, reavaliação do ATS depois de aplicar e foco devolvido ao "+" ao fechar.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 7.1 Testes do `PainelAts` e do modal com MSW (red).
- [ ] 7.2 Implementar o botão, o modal e a integração em `RevisaoCurriculoAdaptado` (green).
- [ ] 7.3 Refatorar e rodar `npm test`.

## Detalhes de Implementação

Techspec: "Visão Geral dos Componentes" e "Fluxo de dados". PRD: RF 1 a 7 e 14 a 18.

Complexidade: high. Dependências: 6.0.

## Critérios de Sucesso

- "+" com nome acessível "Adicionar [skill] ao currículo", só nos pontos de destino skill.
- Ajuste de redação: a experiência apontada vem marcada. Lacuna real: nenhuma vem marcada e a confirmação é obrigatória para aplicar.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Vitest de `PainelAts`, `AdicionarSkillModal` e `RevisaoCurriculoAdaptado`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/features/ajustar-vaga/AdicionarSkillModal.tsx (novo)`
- `frontend/src/features/ajustar-vaga/PainelAts.tsx`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
