# Tarefa 7.0: Anos e nota do ATS

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-b-ats-ponderado.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Calcular anos de experiência pelas datas e a nota por barreira e ranking, com análise inconclusiva e alertas.

<requirements>
- `CalculadorDeAnosDeExperiencia` para períodos em texto livre (português e inglês, "Atual").
- `CalculadorDeNota` com barreira, ranking e valores iniciais calibráveis.
- Análise inconclusiva sem nota e alertas fora da nota (idioma, soft skills).
- `AnalisarAtsResponse` com campos aditivos; consumidores de `CalcularAtsScore` ajustados.
</requirements>

## Subtarefas

- [ ] 7.1 Implementar o cálculo de anos.
- [ ] 7.2 Implementar o cálculo de nota.
- [ ] 7.3 Integrar em `CalcularAtsScore` e nos serviços consumidores.
- [ ] 7.4 Ampliar schema e rota de análise ATS.

## Detalhes de Implementação

Seguir `techspec-job-0048-b-ats-ponderado.md` (Tech Spec B). Dependências: 6.0. Complexidade: high.

## Critérios de Sucesso

- Nota nula quando a análise é inconclusiva.
- Acrescentar evidência nunca reduz a nota.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários e teste metamórfico; testes de serviço e de rota.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/ats_score/domain/`
- `src/jobsync/curriculo/service_layer/analisar_ats_vaga/`
- `src/jobsync/entrypoints/api/schemas/curriculo.py`
