# Tarefa 5.0: Auditoria do currículo, pendências e endpoint de auditoria

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Criar a `AuditoriaDoCurriculo`, serviço de domínio puro que devolve `PendenciaDoCurriculo` com severidade, e expô-la sem IA.

<requirements>
- VO `PendenciaDoCurriculo(codigo, severidade, secao, mensagem, acao)`; severidades `CRITICA` e `ATENCAO`.
- Todos os códigos da tabela "Regras de auditoria" da techspec, com constantes nomeadas para os limites.
- `voz_verbal.py` detecta voz e tempo pelo primeiro verbo; o alvo vem do estado da experiência (atual ou encerrada, a partir do `Periodo`).
- O rascunho carrega `pendencias`. `POST /v1/curriculos/auditar` recebe o rascunho editado e devolve as pendências, local e sem IA.
- Logs só com contagens por código e severidade, sem texto do currículo.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 5.1 Testes vermelhos por código (caso positivo e negativo), incluindo "Desenvolvi", "Desenvolveu" e "Desenvolve" em cargo encerrado.
- [x] 5.2 Implementar VO, regras e `voz_verbal`.
- [x] 5.3 Integrar no `AdaptarCurriculoParaVaga` e no rascunho.
- [x] 5.4 Endpoint, schema e testes do router.
- [x] 5.5 Refatorar e rodar a regressão do contexto `curriculo`.

## Detalhes de Implementação

RF7, RF8, RF10 a RF13, RF19, RF20. Techspec: "Regras de auditoria", "Endpoints de API" e "Observabilidade".

Complexidade: high. Dependências: 3.0, 4.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [x] Testes de unidade dos componentes novos e alterados.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/domain/auditoria_do_curriculo.py (novo)`
- `curriculo/domain/pendencia_do_curriculo.py (novo)`
- `curriculo/domain/voz_verbal.py (novo)`
- `shared_kernel/domain/conquistas_parecidas.py` (movido de `perfil_estruturado/domain`, para evitar ciclo entre domínios)
- `curriculo/domain/rascunho_curriculo_adaptado.py`
- `curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`
- `entrypoints/api/routers/curriculo_router.py` (rota `POST /v1/curriculos/auditar`)
