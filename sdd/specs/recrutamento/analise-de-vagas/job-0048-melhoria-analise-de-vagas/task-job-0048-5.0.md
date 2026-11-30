# Tarefa 5.0: Análise guardada na vaga

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-a-modelo-extracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Guardar a análise na vaga, junto da descrição, e permitir ao usuário excluir a vaga manualmente.

<requirements>
- Migração `0006_vaga_analise.sql` com `analise_json` e `analisada_em`.
- Serializador movido para `vaga/adapters`, com valores padrão na leitura.
- Rotas `POST` e `GET /v1/vagas/{id}/analises` e `DELETE /v1/vagas/{id}`.
- Schemas aditivos; a vaga deve pertencer ao perfil autenticado.
</requirements>

## Subtarefas

- [x] 5.1 Criar a migração e estender `VagaRepository` (impl e fake).
- [x] 5.2 Mover o serializador e adotá-lo em `curriculo_adaptado`.
- [x] 5.3 Criar `AnalisarVagaCapturada` e `ExcluirVagaCapturada`.
- [x] 5.4 Criar as rotas e os schemas aditivos.

## Detalhes de Implementação

Desvios da spec A, documentados:

- **Porta separada.** A spec previa estender `VagaRepository`. Em vez disso, criei `AnaliseDeVagaRepository` (`obter`, `salvar_analise`, `excluir`), implementada por `VagaRepositoryImpl` e pelo fake. Motivo: segregação de interfaces; cinco fakes de testes de outros casos de uso implementam `VagaRepository` e não precisam desses métodos.
- **Chave estrangeira.** `candidatura.vaga_id` referencia `vaga`. A migração `0006` troca a restrição para `ON DELETE SET NULL`, para a exclusão manual da vaga não apagar nem bloquear a candidatura.
- **Perfil na query.** As rotas recebem `perfil_identificador` na query, como as demais; a varredura de autorização (`test_autorizacao_perfil.py`) já cobre as rotas novas.
- **Contrato aditivo.** O teste de `test_routers.py` que comparava o formato exato da análise passou a esperar `senioridade: null`. Os tipos do frontend (`schema.d.ts`) foram regenerados.

Seguir `techspec-job-0048-a-modelo-extracao.md` (Tech Spec A). Dependências: 4.0. Complexidade: medium.

## Critérios de Sucesso

- Análise antiga sem campos novos continua legível.
- Exclusão remove vaga, descrição e análise.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes do repositório com PostgreSQL, serializador, casos de uso e rotas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/shared_kernel/adapters/persistence/migracoes/`
- `src/jobsync/vaga/`
- `src/jobsync/curriculo_adaptado/adapters/serializador_conteudo.py`
- `src/jobsync/entrypoints/api/`
