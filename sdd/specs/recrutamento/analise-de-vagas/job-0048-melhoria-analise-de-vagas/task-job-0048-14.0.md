# Tarefa 14.0: Sugestões de ATS separadas em redação e lacunas

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-f-pendencias-geracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Separar `ajustes_de_redacao` e `lacunas` na resposta de sugestões.

<requirements>
- Porta, adaptador, serviço, schema e frontend com campos aditivos.
- Campo antigo `sugestoes` mantido.
</requirements>

## Subtarefas

- [x] 14.1 Porta e adaptador com parser tolerante.
- [x] 14.2 Schema, rota e frontend.

## Detalhes de Implementação

Seguir `techspec-job-0048-f-pendencias-geracao.md` (Tech Spec F). Complexidade: medium.

### Observações da execução

- Novo value object `SugestoesAts` (`todas` junta as duas listas). A porta ganhou `gerar_separadas`, com padrão que trata tudo como ajuste de redação; só o `GerarSugestoesAtsClient` a sobrescreve, então nenhum fake de teste precisou mudar.
- O prompt pede `ajustes_de_redacao` e `lacunas`; a resposta antiga com `sugestoes` vira ajuste de redação.
- API aditiva em `AnalisarAtsResponse` (`ajustes_de_redacao`, `lacunas`); `sugestoes` mantém as duas listas juntas. Frontend mostra dois grupos quando eles vêm preenchidos. `schema.d.ts` gerado com a descrição "Unprocessable Entity" do Python 3.12, como no CI.

## Critérios de Sucesso

- Resposta traz as duas listas; clientes antigos seguem funcionando.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes unitários e regressão das áreas tocadas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/adapters/gerar_sugestoes_ats_client.py`
- `src/jobsync/entrypoints/api/schemas/`
- `frontend/src/features/ajustar-vaga/`
