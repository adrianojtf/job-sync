# Tarefa 12.0: Catálogo de equivalências na seleção de competências

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-f-pendencias-geracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Usar o catálogo da spec B na `SelecaoDeCompetencias`.

<requirements>
- Casamento por `menciona_termo` e catálogo, sem mudar a assinatura.
- Nunca incluir o que o candidato não comprova.
</requirements>

## Subtarefas

- [x] 12.1 Testes de equivalência.
- [x] 12.2 Trocar o casamento e rodar a regressão de `tests/curriculo`.

## Detalhes de Implementação

Seguir `techspec-job-0048-f-pendencias-geracao.md` (Tech Spec F). Complexidade: medium.

### Observações da execução

- `SelecaoDeCompetencias` recebe `CatalogoDeEquivalencias` opcional. Comprovam o requisito o próprio termo, sinônimos e membros; tecnologia adjacente (RabbitMQ para Kafka) não comprova.

## Critérios de Sucesso

- Equivalentes do catálogo contam como evidência na seleção.
- Testes atuais da seleção passam sem alteração.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes unitários e regressão das áreas tocadas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/selecao_de_competencias.py`
