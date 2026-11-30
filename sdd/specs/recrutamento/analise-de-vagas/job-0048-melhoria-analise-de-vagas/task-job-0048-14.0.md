# Tarefa 14.0: Sugestões de ATS separadas em redação e lacunas

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-f-pendencias-geracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Separar `ajustes_de_redacao` e `lacunas` na resposta de sugestões.

<requirements>
- Porta, adaptador, serviço, schema e frontend com campos aditivos.
- Campo antigo `sugestoes` mantido.
</requirements>

## Subtarefas

- [ ] 14.1 Porta e adaptador com parser tolerante.
- [ ] 14.2 Schema, rota e frontend.

## Detalhes de Implementação

Seguir `techspec-job-0048-f-pendencias-geracao.md` (Tech Spec F). Complexidade: medium.

## Critérios de Sucesso

- Resposta traz as duas listas; clientes antigos seguem funcionando.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários e regressão das áreas tocadas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/adapters/gerar_sugestoes_ats_client.py`
- `src/jobsync/entrypoints/api/schemas/`
- `frontend/src/features/ajustar-vaga/`
