# Tarefa 1.0: Base de medição e linha de base

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-c-anuncio-viabilidade-base.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Criar a base de gabaritos dos casos 001 a 008 e a suíte que mede a nota atual das análises, para comparar antes e depois das demais tasks.

<requirements>
- Um gabarito JSON por caso, com decisão final do autor, status da anotação e nota atual medida.
- Carregador de gabaritos e métricas de concordância, erros de casamento, nota e consistência.
- Suíte executada só com `JOBSYNC_AVALIACAO=1`; sem a variável, os testes se pulam.
- Nunca gravar nem imprimir o texto de vagas ou currículos; o índice local fica fora do Git.
</requirements>

## Subtarefas

- [x] 1.1 Definir o formato do gabarito e criar os arquivos `caso-001.json` a `caso-008.json`.
- [x] 1.2 Implementar o carregador e as métricas (`TestCalculadorDeConcordancia`).
- [x] 1.3 Implementar o relatório de medição e o índice local ignorado pelo Git.
- [x] 1.4 Documentar como carregar as vagas e gerar a linha de base.

## Detalhes de Implementação

Seguir `techspec-job-0048-c-anuncio-viabilidade-base.md` (Tech Spec C). Dependências: —. Complexidade: medium.

## Critérios de Sucesso

- Concordância calculada só nos casos independentes.
- Relatório gerado a partir de gabaritos sintéticos nos testes.
- Nenhum texto de terceiros no repositório.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes das métricas com gabaritos sintéticos.
- [x] Teste de que a suíte se pula sem `JOBSYNC_AVALIACAO`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- Novo `src/jobsync/tests/avaliacao_analises/`
- `.gitignore`
- `caso-referencia-*.md`
