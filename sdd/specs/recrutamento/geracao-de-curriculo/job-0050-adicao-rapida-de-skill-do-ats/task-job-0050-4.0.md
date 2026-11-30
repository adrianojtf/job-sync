# Tarefa 4.0: Perfil: substituição de responsabilidade e caso de uso AplicarAdicaoDeSkillNoPerfil

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

O perfil grava a skill e as reescritas aceitas em uma única operação, respeitando `gravar_elucidacoes_no_perfil`.

<requirements>
- `tem_responsabilidade` e `com_responsabilidade_substituida`, com o original localizado pelo texto normalizado.
- O caso de uso revalida a guarda de cada substituição, adiciona a skill e salva uma única vez.
- Original não encontrado entra em `substituicoes_nao_encontradas`, e a skill é gravada mesmo assim.
- Chama `com_tecnologias_das_experiencias()` antes de salvar; com a gravação desligada, devolve o perfil sem mudança.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 4.1 Testes do agregado e do caso de uso (red).
- [ ] 4.2 Implementar métodos e caso de uso (green).
- [ ] 4.3 Refatorar e rodar os testes de `perfil_estruturado`.

## Detalhes de Implementação

Techspec: "Regras do caso de uso de perfil" e "Decisões Principais" (4). PRD: RF 17.

Complexidade: medium. Dependências: 1.0.

## Critérios de Sucesso

- `tem_responsabilidade` e `com_responsabilidade_substituida`, com o original localizado pelo texto normalizado.
- O caso de uso revalida a guarda de cada substituição, adiciona a skill e salva uma única vez.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes de `PerfilEstruturado` e de `AplicarAdicaoDeSkillNoPerfil`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/perfil_estruturado/domain/perfil_estruturado.py`
- `src/jobsync/perfil_estruturado/service_layer/aplicar_adicao_de_skill_no_perfil/ (novo)`
- `src/jobsync/tests/perfil_estruturado/`
