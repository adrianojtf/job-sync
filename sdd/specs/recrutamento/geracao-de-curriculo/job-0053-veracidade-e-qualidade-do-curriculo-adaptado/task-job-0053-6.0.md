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

- [ ] 6.1 Testes vermelhos do caso de uso e do router (409 e 200).
- [ ] 6.2 Implementar backend do checkpoint.
- [ ] 6.3 Vitest de `PontosParaConferir` e de `RevisaoCurriculoAdaptado`; implementar a UI.
- [ ] 6.4 Playwright: pendência crítica, reconhecimento e geração.
- [ ] 6.5 Refatorar e rodar as regressões.

## Detalhes de Implementação

RF14. Techspec: "Interfaces Principais", "Endpoints de API" e "Testes de Serviço".

Complexidade: medium. Dependências: 5.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/service_layer/gerar_pdf_curriculo_revisado/`
- `entrypoints/api/routers/curriculo_router.py`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
- `frontend/src/features/ajustar-vaga/PontosParaConferir.tsx`
- `frontend/src/features/ajustar-vaga/LacunasTecnologiaAviso.tsx`
- `frontend/e2e/`
