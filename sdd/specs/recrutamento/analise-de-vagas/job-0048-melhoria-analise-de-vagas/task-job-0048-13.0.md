# Tarefa 13.0: Anonimização dos adaptadores de geração

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-f-pendencias-geracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Anonimizar o texto do candidato nos pedidos ao GPT dos adaptadores de seção, experiência, equivalências e lacunas.

<requirements>
- `ContextoVaga` com `termos_pessoais` preenchido nos quatro pontos que o constroem.
- Prompt sem nome, e-mail e links; saída sem `[removido]`.
</requirements>

## Subtarefas

- [x] 13.1 Campo em `ContextoVaga` e preenchimento nos quatro pontos.
- [x] 13.2 Anonimizar em cada adaptador, com testes.
- [ ] 13.3 Revisar com o autor o texto do perfil gerado.

## Detalhes de Implementação

Seguir `techspec-job-0048-f-pendencias-geracao.md` (Tech Spec F). Complexidade: high.

### Observações da execução

- `ContextoVaga.termos_pessoais` (nome, e-mail, link) preenchido em `AdaptarCurriculoParaVaga`, `CandidatarNaVagaExterna` e na rota de lacunas. Helper `curriculo/adapters/anonimizacao_do_contexto.py`.
- Anonimizados: conteúdo da seção, texto da experiência, descrições do identificador de equivalências e histórico das lacunas. A descrição da vaga não é alterada.
- Pendente: 13.3 (revisão do autor do texto de perfil gerado). A rota de refino (`ContextoVagaSchema.to_domain`) não recebe dados do candidato e segue sem termos pessoais; os contatos são removidos mesmo assim.
- Verificação: o Postgres de testes não estava acessível nesta etapa; a suíte rodou sem os testes que exigem `DATABASE_URL` (36 falham só por isso, como antes).

## Critérios de Sucesso

- Nenhum dado pessoal nos prompts dos quatro adaptadores.
- Texto gerado sem marcador de remoção.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes unitários e regressão das áreas tocadas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/contexto_vaga.py`
- `src/jobsync/curriculo/adapters/`
- `src/jobsync/vaga_externa/service_layer/candidatar_na_vaga_externa/service.py`
- `src/jobsync/entrypoints/api/routers/curriculo_router.py`
- `src/jobsync/entrypoints/api/schemas/curriculo.py`
