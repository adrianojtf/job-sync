# Tarefa 3.0: API do ATS: campo curriculo_em_edicao e achados na resposta

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

O endpoint de análise do ATS aceita o rascunho em edição como fonte e devolve `achados`, de forma aditiva.

<requirements>
- `curriculo_em_edicao` opcional, exclusivo com `pdf_base64` e `curriculo_adaptado_id` (422).
- `perfil_identificador` continua exigido para identificar o dono.
- `AnalisarAtsResponse.achados` aditivo; contrato antigo preservado.
- Nada é persistido.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 3.1 Testes de router: rascunho válido, exclusividade e contrato antigo (red).
- [ ] 3.2 Implementar schema, fonte e response (green).
- [ ] 3.3 Refatorar e rodar os testes de API.

## Detalhes de Implementação

Techspec: "Endpoints de API" e "Conformidade com Padrões" (desvio documentado). PRD: RF 4 a 6.

Complexidade: medium. Dependências: 2.0.

## Critérios de Sucesso

- `curriculo_em_edicao` opcional, exclusivo com `pdf_base64` e `curriculo_adaptado_id` (422).
- `perfil_identificador` continua exigido para identificar o dono.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes dos routers e dos schemas.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/entrypoints/api/routers/curriculo_router.py`
- `src/jobsync/entrypoints/api/schemas/curriculo.py`
- `src/jobsync/entrypoints/api/curriculo_pre_montado.py`
- `src/jobsync/tests/entrypoints/api/test_routers.py`
