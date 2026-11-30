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

- [x] 7.1 Implementar o cálculo de anos.
- [x] 7.2 Implementar o cálculo de nota.
- [x] 7.3 Integrar em `CalcularAtsScore` e nos serviços consumidores.
- [x] 7.4 Ampliar schema e rota de análise ATS.

## Detalhes de Implementação

Observações da implementação:

- **Anos.** `CalculadorDeAnosDeExperiencia` reaproveita `Periodo` do `shared_kernel`. Com o currículo-base do autor e `hoje` em 2026-11-30, dá 71 meses (5 anos e 11 meses). O cargo é o texto da mesma linha do período, quando traz um cargo; senão, o da linha seguinte. Suporte e formação não contam.
- **Nota.** `CalculadorDeNota`: pesos 70/20/10 renormalizados pelas classes presentes; tetos 69 (obrigatório ausente), 84 (obrigatório parcial ou incerto), 49 (barreira ausente) e 69 (barreira incerta). Coberturas: coberto 1, adjacente 0,7, parcial e incerto 0,5, ausente 0. Faixas: alta a partir de 85, média a partir de 70, baixa a partir de 50. Todos são valores iniciais, a calibrar na task 9.0. Há teste de propriedade: acrescentar evidência nunca reduz a nota.
- **Inconclusiva.** Sem requisitos avaliáveis, `nota` é `None`. Mudança de contrato (aditiva no schema, mas `nota` passou a aceitar nulo): `AnalisarAtsResponse`, `VagaDescobertaResponse` e `CandidatarVagaExternaResponse`. Ajustados: ordenação da descoberta (inconclusiva por último), prompt de sugestões, Streamlit legado e componentes do frontend.
- **Alertas.** Idioma não comprovado, soft skill sem evidência e anos não calculáveis ficam fora da nota. O idioma implícito também é avaliado, só para o alerta.
- **Testes existentes ajustados** porque assumiam que vaga sem requisitos tinha nota 100 (descoberta de vagas e candidatura em vaga externa).

Seguir `techspec-job-0048-b-ats-ponderado.md` (Tech Spec B). Dependências: 6.0. Complexidade: high.

## Critérios de Sucesso

- Nota nula quando a análise é inconclusiva.
- Acrescentar evidência nunca reduz a nota.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes unitários e teste metamórfico; testes de serviço e de rota.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/ats_score/domain/`
- `src/jobsync/curriculo/service_layer/analisar_ats_vaga/`
- `src/jobsync/entrypoints/api/schemas/curriculo.py`
