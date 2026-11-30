# Tarefa 2.0: ClienteJev com Choice e Noul

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-a-modelo-extracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Estender o `ClienteJev` para perguntas Choice e Noul, usadas pelas tasks 3.0, 4.0, 8.0 e 9.0, e confirmar o formato real de resposta do SDK `typesafe-sdk==0.6.0`.

<requirements>
- `avaliar_escolhas` e `avaliar_nouls` ao lado de `avaliar_scores`, com tipos de pergunta e resposta.
- Confirmar no SDK instalado o formato de resposta (`scores` contra `answers`) e isolar em funções `_mapear_*`.
- Erros do SDK viram `RuntimeError`/`ValueError` controlados, sem registrar conteúdo.
</requirements>

## Subtarefas

- [x] 2.1 Inspecionar o SDK 0.6.0 (classes `Choice`, `Noul`, resposta) e registrar o achado.
- [x] 2.2 Criar `PerguntaEscolha`, `RespostaEscolhaJev`, `PerguntaNoul` e `avaliar_escolhas`/`avaliar_nouls`.
- [x] 2.3 Cobrir mapeamento e erros com fakes (`TestClienteJev`).

## Detalhes de Implementação

Achado do item 2.1: no SDK `typesafe-sdk==0.6.0`, `SystemOneResponse` expõe `answers` e também as visões `scores`, `choices` (`choice`, `probabilities`, `confidence`) e `nouls` (`noul`). O código existente, que lê `scores`, está correto. O cliente agrega os três tipos em `avaliar(...)`, com uma única requisição.

Seguir `techspec-job-0048-a-modelo-extracao.md` (Tech Spec A). Dependências: —. Complexidade: medium.

## Critérios de Sucesso

- Respostas Choice e Noul mapeadas para tipos de domínio.
- Comportamento atual de `avaliar_scores` preservado.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes de mapeamento, probabilidades inválidas, erro do SDK e chave ausente.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/shared_kernel/adapters/cliente_jev_client.py`
- `src/jobsync/tests/shared_kernel/test_cliente_jev_client.py`
