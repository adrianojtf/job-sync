# Tarefa 4.0: Executor de tarefas: porta, ExecutorSequencial e adapter em threads com teto global

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Porta `ExecutorDeTarefas` para o serviço paralelizar sem conhecer threads, com o adapter de threads limitado por um semáforo global de chamadas externas (6 por processo).

<requirements>
- `ExecutorDeTarefas.executar_todas(tarefas) -> tuple` devolve os resultados na ordem de entrada.
- Na primeira exceção, cancela o que ainda não começou e relança essa exceção.
- `ExecutorSequencial` reproduz o comportamento atual (padrão e usado em testes).
- Adapter em threads usa `ThreadPoolExecutor` e um `BoundedSemaphore` global por processo; teto lido de `JOBSYNC_MAX_CHAMADAS_IA` (padrão 6, inteiro maior que zero).
- O teto vale entre requisições simultâneas, não por chamada.
- A porta fica em `shared_kernel/domain` sem importar infraestrutura; `threading` só no adapter.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [x] 4.1 Testes vermelhos: ordem preservada; primeira exceção relançada e pendentes canceladas; contador atômico mostra que a concorrência nunca passa do teto; o teto vale entre duas chamadas simultâneas de `executar_todas`; sequencial equivale ao laço; configuração inválida.
- [x] 4.2 Implementar porta e adapters (green).
- [x] 4.3 Refatorar e rodar `lint-imports`.

## Detalhes de Implementação

Techspec: "Interfaces Principais" (`ExecutorDeTarefas`) e "Decisões Principais" (porta, threads e teto global). PRD: RF5, RF7.

Complexidade: medium. Dependências: nenhuma.

## Critérios de Sucesso

- Concorrência medida nunca passa de 6 mesmo com várias chamadas simultâneas.
- Import-linter continua com os 3 contratos mantidos.

## Testes da Tarefa

- [x] Testes do executor sequencial e do executor em threads.
- [x] Regressão: `tests/shared_kernel`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/shared_kernel/domain/executor_de_tarefas_port.py (novo)`
- `src/jobsync/shared_kernel/adapters/executor_de_tarefas_em_threads.py (novo)`
- `src/jobsync/tests/shared_kernel/test_executor_de_tarefas.py (novo)`
