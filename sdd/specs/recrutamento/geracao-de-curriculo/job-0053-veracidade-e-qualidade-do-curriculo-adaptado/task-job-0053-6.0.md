# Tarefa 6.0: Checkpoint do PDF e interface de pendências

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Reunir as pendências na tela de revisão e exigir o reconhecimento das críticas antes de gerar o PDF.

<requirements>
- `GerarPdfCurriculoRevisado` aceita `criticas_reconhecidas`; com crítica e sem reconhecimento, levanta `PendenciasCriticasNaoReconhecidas` e a API responde 409 com `PENDENCIAS_CRITICAS`.
- `PontosParaConferir` lista as pendências com severidade em texto e ação direta. A auditoria é refeita a cada edição, com debounce.
- O botão de PDF mostra quantas críticas restam e oferece "gerar mesmo assim". Atenção nunca bloqueia.
- `LacunasTecnologiaAviso` passa a usar a mesma lista de pendências.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 6.1 Testes vermelhos do caso de uso e do router (409 e 200).
- [x] 6.2 Implementar backend do checkpoint.
- [x] 6.3 Vitest de `PontosParaConferir` e de `RevisaoCurriculoAdaptado`; implementar a UI.
- [x] 6.4 Playwright: pendência crítica, reconhecimento e geração.
- [x] 6.5 Refatorar e rodar as regressões.

## Registro da execução

- O PDF da tela sai de `SalvarCurriculoAdaptado` e `AtualizarCurriculoAdaptado`, não só de `GerarPdfCurriculoRevisado`. O checkpoint vale nos três casos de uso e usa a mesma regra de domínio (`exigir_reconhecimento_das_criticas`). `POST /v1/curriculos-adaptados`, `PUT /v1/curriculos-adaptados/{id}` e `POST /v1/curriculos-revisados` respondem 409 com `PENDENCIAS_CRITICAS`.
- O servidor confere as pendências que o cliente envia no rascunho (a tela as recebe da adaptação e da rota de auditoria). Ele não recalcula a auditoria no PDF. É um checkpoint de reconhecimento do usuário, não uma barreira contra um cliente adulterado.
- O fluxo legado `adaptar_curriculo` não tem revisão e passa `criticas_reconhecidas=True`.
- A tela de edição de um currículo salvo (`EditarCurriculoAdaptadoPage`) não tem perfil de origem nem pendências guardadas; o checkpoint não aparece nela.
- Não cumprido: `LacunasTecnologiaAviso` continua com a própria lista (`lacunas_tecnologia`). A auditoria não tem um código de pendência para essa lacuna; unir as duas listas exige decidir um código novo. Fica para decisão.

## Detalhes de Implementação

RF14. Techspec: "Interfaces Principais", "Endpoints de API" e "Testes de Serviço".

Complexidade: medium. Dependências: 5.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [x] Testes de unidade dos componentes novos e alterados.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/service_layer/gerar_pdf_curriculo_revisado/`
- `entrypoints/api/routers/curriculo_router.py`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
- `frontend/src/features/ajustar-vaga/PontosParaConferir.tsx`
- `frontend/src/features/ajustar-vaga/LacunasTecnologiaAviso.tsx`
- `frontend/e2e/`
