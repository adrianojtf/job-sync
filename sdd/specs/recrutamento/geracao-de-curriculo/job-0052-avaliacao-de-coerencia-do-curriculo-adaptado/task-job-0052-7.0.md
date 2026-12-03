# Tarefa 7.0: Front: botão Avaliar e PainelCoerencia na tela de revisão

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Adicionar à tela de revisão o botão "Avaliar" e o painel com o score geral, as seções com score e nível, e as ações sugeridas nas seções sinalizadas.

<requirements>
- Botão disponível apenas quando o rascunho tem origem em perfil estruturado (RF1); indisponível com explicação sem o Jev.
- Painel com score geral, variação, lista de seções com rótulo textual de nível e ação sugerida nas sinalizadas.
- Clicar na seção leva ao campo correspondente.
- Aviso de que a avaliação mede coerência e fidelidade ao perfil, sem verificação factual externa.
- Indicação de "avaliação desatualizada" e mensagem de erro clara.
- Acessibilidade: o nível nunca depende só da cor; foco e leitores de tela cobertos.
- Score baixo nunca impede salvar ou gerar o PDF.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 7.1 Vitest de `PainelCoerencia` e do botão em `RevisaoCurriculoAdaptado` (red).
- [x] 7.2 Implementar painel e integração (green).
- [x] 7.3 Atualizar o protótipo `revisao_curriculo_adaptado_prototipo.html`, refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Componentes" (frontend). PRD: "Experiência do Usuário", RF1, RF6 a RF11.

Complexidade: high. Dependências: 6.0.

## Critérios de Sucesso

- O fluxo de revisão atual continua igual quando a avaliação não é usada.
- Os requisitos de acessibilidade do PRD estão cobertos por testes.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Vitest de `PainelCoerencia` e de `RevisaoCurriculoAdaptado`.
- [x] Regressão: `npm test` do frontend.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/features/ajustar-vaga/PainelCoerencia.tsx (novo)`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
- `frontend/src/features/ajustar-vaga/PainelAts.tsx` (modelo)
- `sdd/prototipos/revisao_curriculo_adaptado_prototipo.html`
