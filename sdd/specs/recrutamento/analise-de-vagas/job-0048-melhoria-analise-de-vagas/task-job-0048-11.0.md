# Tarefa 11.0: Métrica de falso positivo por grupo

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-f-pendencias-geracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Fazer a base de medição não contar cobertura por grupo de alternativas como falso positivo.

<requirements>
- Requisitos de grupo cobertos por equivalente saem dos falsos positivos.
- O relatório lista `cobertos_por_grupo`.
</requirements>

## Subtarefas

- [ ] 11.1 Ajustar `CalculadorDeErrosDeCasamento` e o medidor.
- [ ] 11.2 Mostrar a lista nova no relatório e regerar `resultados-medicao`.

## Detalhes de Implementação

Seguir `techspec-job-0048-f-pendencias-geracao.md` (Tech Spec F). Complexidade: low.

## Critérios de Sucesso

- Os casos 003 e 007 deixam de reportar Kafka, Kubernetes, FastAPI e NestJS como falsos positivos.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários e regressão das áreas tocadas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/tests/avaliacao_analises/`
