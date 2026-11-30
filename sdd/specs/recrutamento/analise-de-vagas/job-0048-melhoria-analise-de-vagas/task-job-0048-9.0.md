# Tarefa 9.0: Análise do anúncio, medição final e estudo do Jev

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-c-anuncio-viabilidade-base.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Ampliar a análise do anúncio, ponderar o score e executar a medição final e o estudo do Jev.

<requirements>
- Três perguntas Noul (senioridade, modalidade, tipo de contrato) e duas Score (exigência desproporcional, descrição genérica).
- `calcular_score_ponderado` com pesos iniciais documentados.
- Medição final, relatório e estudo de viabilidade do Jev.
- Contrato aditivo e avaliação não bloqueante.
</requirements>

## Subtarefas

- [ ] 9.1 Estender `AvaliadorDescricaoVagaJevClient` e o domínio.
- [ ] 9.2 Implementar o score ponderado e o schema.
- [ ] 9.3 Rodar a medição, registrar o relatório e o estudo e calibrar os valores iniciais.

## Detalhes de Implementação

Seguir `techspec-job-0048-c-anuncio-viabilidade-base.md` (Tech Spec C). Dependências: 1.0, 5.0, 8.0. Complexidade: high.

## Critérios de Sucesso

- Avaliação do anúncio informa os três itens e os sinais de alerta.
- Relatório com comparação antes e depois.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários do avaliador e do score; medição com chaves reais quando disponíveis.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/vaga/`
- `src/jobsync/shared_kernel/domain/score_avaliacao.py`
