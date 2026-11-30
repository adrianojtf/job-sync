# Tarefa 13.0: Anonimização dos adaptadores de geração

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-f-pendencias-geracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Anonimizar o texto do candidato nos pedidos ao GPT dos adaptadores de seção, experiência, equivalências e lacunas.

<requirements>
- `ContextoVaga` com `termos_pessoais` preenchido nos quatro pontos que o constroem.
- Prompt sem nome, e-mail e links; saída sem `[removido]`.
</requirements>

## Subtarefas

- [ ] 13.1 Campo em `ContextoVaga` e preenchimento nos quatro pontos.
- [ ] 13.2 Anonimizar em cada adaptador, com testes.
- [ ] 13.3 Revisar com o autor o texto do perfil gerado.

## Detalhes de Implementação

Seguir `techspec-job-0048-f-pendencias-geracao.md` (Tech Spec F). Complexidade: high.

## Critérios de Sucesso

- Nenhum dado pessoal nos prompts dos quatro adaptadores.
- Texto gerado sem marcador de remoção.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários e regressão das áreas tocadas.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/contexto_vaga.py`
- `src/jobsync/curriculo/adapters/`
- `src/jobsync/vaga_externa/service_layer/candidatar_na_vaga_externa/service.py`
- `src/jobsync/entrypoints/api/routers/curriculo_router.py`
- `src/jobsync/entrypoints/api/schemas/curriculo.py`
