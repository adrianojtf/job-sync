# Tarefa 6.0: Gravação da elucidação no perfil: caso de uso e endpoint

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Grava os itens aprovados na experiência do perfil quando a configuração estiver ligada.

<requirements>
- Itens aprovados vão para conquista, responsabilidade, contexto ou skill conforme o destino.
- Com a configuração desligada, o perfil não muda e a resposta informa isso.
- Conquista segue o banco da JOB-0042, com origem de elucidação guiada.
- Reaproveita o padrão do endpoint de conquistas.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 6.1 Testes do caso de uso e do router (red).
- [x] 6.2 Implementar caso de uso e endpoint (green).
- [x] 6.3 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Endpoints de API". PRD: RF 23 a 26.

Complexidade: medium. Dependências: 4.0, 5.0.

## Critérios de Sucesso

- Itens aprovados vão para conquista, responsabilidade, contexto ou skill conforme o destino.
- Com a configuração desligada, o perfil não muda e a resposta informa isso.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Testes de `AplicarElucidacaoNoPerfil` e do router.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/perfil_estruturado/service_layer/aplicar_elucidacao_no_perfil/ (novo)`
- `src/jobsync/entrypoints/api/routers/`
- `src/jobsync/entrypoints/api/dependencies.py`
