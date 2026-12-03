# Tarefa 5.0: Endpoint POST /v1/curriculos/avaliacoes-coerencia

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Expor o caso de uso por HTTP, com schemas, dependência, tratamento de erros e documentação.

<requirements>
- Schemas `AvaliarCoerenciaRequest` (perfil, vaga, idioma e `curriculo_em_edicao` com `RascunhoCurriculoAdaptadoSchema`) e `AvaliacaoCoerenciaResponse` (reaproveita `ResultadoDimensaoAvaliacaoResponse`).
- Rota no `curriculo_router.py`, herdando `exigir_perfil_da_requisicao`.
- Respostas 200, 404 (perfil), 422 (entrada inválida) e 502 (`ProblemaResponse`).
- `obter_service_avaliar_coerencia` e `ServiceAvaliarCoerenciaDep` no `dependencies.py`.
- Seção do README (Endpoints de avaliação) atualizada, com a limitação de não haver verificação factual externa.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 5.1 Testes do router com serviço falso: 200, 404, 422, 502 e schema OpenAPI (red).
- [x] 5.2 Implementar schemas, rota e dependência (green).
- [x] 5.3 Refatorar, atualizar o README e rodar os testes.

## Detalhes de Implementação

Techspec: "Endpoints de API". PRD: RF1, RF3, RF11.

Complexidade: medium. Dependências: 4.0.

## Critérios de Sucesso

- O contrato HTTP corresponde à tech spec.
- Texto do currículo não aparece em logs.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Testes do router de avaliação de coerência.
- [x] Regressão: suíte de `tests/entrypoints/api`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/entrypoints/api/routers/curriculo_router.py`
- `src/jobsync/entrypoints/api/dependencies.py`
- `src/jobsync/entrypoints/api/schemas/curriculo.py`
- `src/jobsync/entrypoints/api/schemas/avaliacao.py`
- `src/jobsync/entrypoints/api/schemas/__init__.py`
- `README.md`
