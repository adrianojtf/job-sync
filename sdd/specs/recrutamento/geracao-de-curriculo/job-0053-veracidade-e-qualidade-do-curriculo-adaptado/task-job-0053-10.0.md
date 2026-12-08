# Tarefa 10.0: Perguntas de elucidação para produtos, framework por cargo e versão

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Completar o perfil com perguntas ao usuário, sem inferir nenhum dado.

<requirements>
- Perguntas para produtos e sistemas nomeados, framework do cargo atual e versão de tecnologia, reaproveitando o fluxo do JOB-0043.
- A resposta só entra no perfil e no currículo após a confirmação do usuário.
- Respostas de skill gravam a origem `INFORMADA`.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 10.1 Testes vermelhos dos geradores de pergunta e da aplicação no perfil.
- [ ] 10.2 Implementar perguntas e aplicação (respeitando `gravar_elucidacoes_no_perfil`).
- [ ] 10.3 UI no bloco de pendências; Vitest e E2E.
- [ ] 10.4 Refatorar, rodar a regressão e a verificação final (`lint-imports`, suíte completa, front).

## Detalhes de Implementação

RF28, RF29. Techspec: "Ordem de Construção" (etapa 10).

Complexidade: medium. Dependências: 3.0, 6.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/service_layer/gerar_perguntas_de_elucidacao/`
- `curriculo/domain/elucidacao.py`
- `perfil_estruturado/service_layer/aplicar_elucidacao_no_perfil/`
- `frontend/src/features/ajustar-vaga/ElucidarEMelhorar.tsx`
