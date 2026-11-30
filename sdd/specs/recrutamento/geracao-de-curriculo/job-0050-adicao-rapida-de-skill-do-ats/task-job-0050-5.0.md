# Tarefa 5.0: Endpoint POST /v1/perfil-estruturado/{id}/experiencias/{indice}/adicoes-de-skill

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Expõe a gravação da skill e das reescritas aceitas na experiência do perfil.

<requirements>
- Request com `skill` e `substituicoes` (original e nova); response com `perfil` e `substituicoes_nao_encontradas`.
- Perfil ou experiência inexistente devolve 404; corpo inválido devolve 422.
- Contratos existentes do perfil intactos.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 5.1 Testes de router com repositório fake (red).
- [x] 5.2 Implementar schemas, rota e dependência (green).
- [x] 5.3 Refatorar e rodar os testes de API.

## Detalhes de Implementação

Techspec: "Endpoints de API". PRD: RF 17.

Complexidade: medium. Dependências: 4.0.

## Critérios de Sucesso

- Request com `skill` e `substituicoes` (original e nova); response com `perfil` e `substituicoes_nao_encontradas`.
- Perfil ou experiência inexistente devolve 404; corpo inválido devolve 422.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Testes do router de adição de skill no perfil.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/entrypoints/api/schemas/perfil_estruturado.py`
- `src/jobsync/entrypoints/api/routers/perfil_estruturado_router.py`
- `src/jobsync/entrypoints/api/dependencies.py`
- `src/jobsync/tests/entrypoints/api/test_adicao_de_skill_router.py (novo)`
