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

- [ ] 5.1 Criar a migração e estender `VagaRepository` (impl e fake).
- [ ] 5.2 Mover o serializador e adotá-lo em `curriculo_adaptado`.
- [ ] 5.3 Criar `AnalisarVagaCapturada` e `ExcluirVagaCapturada`.
- [ ] 5.4 Criar as rotas e os schemas aditivos.

## Detalhes de Implementação

Seguir `techspec-job-0048-a-modelo-extracao.md` (Tech Spec A). Dependências: 4.0. Complexidade: medium.

## Critérios de Sucesso

- Análise antiga sem campos novos continua legível.
- Exclusão remove vaga, descrição e análise.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes do repositório com PostgreSQL, serializador, casos de uso e rotas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/shared_kernel/adapters/persistence/migracoes/`
- `src/jobsync/vaga/`
- `src/jobsync/curriculo_adaptado/adapters/serializador_conteudo.py`
- `src/jobsync/entrypoints/api/`
