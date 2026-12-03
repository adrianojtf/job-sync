# Tarefa 4.0: Caso de uso AvaliarCoerenciaCurriculoAdaptado

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Orquestrar a avaliação: carregar o perfil, montar uma tarefa por seção, rodar em paralelo no `ExecutorDeTarefas`, agregar o score geral e converter falhas em indisponibilidade.

<requirements>
- DTOs de entrada (perfil, vaga, idioma, rascunho) e validador de entrada.
- Perfil ausente produz erro de validação; o perfil é lido no servidor pelo `PerfilEstruturadoRepository`.
- Tarefas: rascunho inteiro, resumo, uma por experiência estruturada e competências (N+3).
- Execução por `ExecutorDeTarefas`; a ordem de saída segue a ordem das seções.
- Falha de qualquer tarefa vira `AvaliacaoCoerenciaIndisponivel`, sem resultado parcial.
- `medir_etapa` no total e por seção, sem registrar texto do currículo.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 4.1 Testes do serviço com porta falsa e `ExecutorSequencial`: tarefas por tipo, perfil ausente, ordem, erro vira indisponibilidade, rascunho sem experiências estruturadas (red).
- [ ] 4.2 Implementar serviço, DTOs, validador e exceção (green).
- [ ] 4.3 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Visão Geral dos Componentes", "Interfaces Principais", "Pontos de Integração" e "Monitoramento e Observabilidade". PRD: RF3, RF8, RF11.

Complexidade: medium. Dependências: 2.0, 3.0.

## Critérios de Sucesso

- Reproduz a matriz de dimensões da tech spec ao montar as tarefas.
- Falha de uma seção não devolve score geral enganoso.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes de `AvaliarCoerenciaCurriculoAdaptado`.
- [ ] Regressão: suíte do contexto `curriculo`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/service_layer/avaliar_coerencia_curriculo_adaptado/ (novo)`
- `src/jobsync/curriculo/service_layer/avaliar_experiencia/` (modelo)
- `src/jobsync/shared_kernel/domain/executor_de_tarefas_port.py`
- `src/jobsync/perfil_estruturado/domain/perfil_estruturado_repository.py`
- `src/jobsync/shared_kernel/domain/medicao_de_etapa.py`
