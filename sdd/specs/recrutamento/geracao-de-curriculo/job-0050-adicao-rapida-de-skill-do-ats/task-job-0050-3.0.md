# Tarefa 3.0: Endpoint POST /v1/curriculos/encaixes-de-skill

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Expõe a proposta de encaixe, sem persistir nada.

<requirements>
- Request com `skill`, `experiencias` (índice, cargo, empresa e responsabilidades) e os campos de vaga e termos pessoais de `ElucidacaoRequest`.
- Response com `propostas` (índices, original e reescrita).
- Entrada inválida devolve 422 e falha da IA devolve 502, como nos demais endpoints de elucidação.
- Composição em `dependencies.py`; contratos existentes intactos.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 3.1 Testes de router com fake do serviço (red).
- [ ] 3.2 Implementar schemas, rota e dependência (green).
- [ ] 3.3 Refatorar e rodar os testes de API.

## Detalhes de Implementação

Techspec: "Endpoints de API". PRD: RF 8 a 12.

Complexidade: medium. Dependências: 2.0.

## Critérios de Sucesso

- Request com `skill`, `experiencias` (índice, cargo, empresa e responsabilidades) e os campos de vaga e termos pessoais de `ElucidacaoRequest`.
- Response com `propostas` (índices, original e reescrita).
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes do router de encaixes de skill.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/entrypoints/api/schemas/encaixe_de_skill.py (novo)`
- `src/jobsync/entrypoints/api/routers/curriculo_router.py`
- `src/jobsync/entrypoints/api/dependencies.py`
- `src/jobsync/tests/entrypoints/api/test_encaixe_de_skill_router.py (novo)`
