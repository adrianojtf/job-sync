# Tarefa 4.0: Perfil: campo gravar_elucidacoes_no_perfil, métodos com_* e persistência

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

O agregado `PerfilEstruturado` ganha a configuração de gravação e métodos imutáveis para responsabilidade, skill e contexto da experiência.

<requirements>
- `gravar_elucidacoes_no_perfil` com padrão `True`, inclusive em perfis já salvos.
- `com_responsabilidade_na_experiencia`, `com_skill_na_experiencia` (sem repetir por `chave_de_tecnologia`) e `com_contexto_na_experiencia`.
- Índice inválido lança `ExperienciaNaoEncontrada`.
- O campo trafega no salvar e no buscar perfil.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 4.1 Testes do agregado, do repositório fake e do salvar/buscar (red).
- [ ] 4.2 Implementar agregado, repositório e DTOs (green).
- [ ] 4.3 Refatorar e rodar os testes de `perfil_estruturado`.

## Detalhes de Implementação

Techspec: "Modelos de Dados" e "Decisões Principais" (3). PRD: RF 23 a 26.

Complexidade: medium. Dependências: nenhuma.

## Critérios de Sucesso

- `gravar_elucidacoes_no_perfil` com padrão `True`, inclusive em perfis já salvos.
- `com_responsabilidade_na_experiencia`, `com_skill_na_experiencia` (sem repetir por `chave_de_tecnologia`) e `com_contexto_na_experiencia`.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes de `PerfilEstruturado` e dos casos de uso de salvar e buscar.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/perfil_estruturado/domain/perfil_estruturado.py`
- `src/jobsync/perfil_estruturado/adapters/perfil_estruturado_repository_impl.py`
- `src/jobsync/perfil_estruturado/adapters/perfil_estruturado_repository_fake.py`
- `src/jobsync/perfil_estruturado/service_layer/salvar_perfil_estruturado/`
