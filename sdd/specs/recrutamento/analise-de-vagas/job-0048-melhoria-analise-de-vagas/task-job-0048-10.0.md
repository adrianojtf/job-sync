# Tarefa 10.0: Geração do currículo com a análise nova

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-e-geracao-curriculo.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Fazer a geração do currículo adaptado consumir a análise detalhada, com versão só quando confirmada.

<requirements>
- Formatador único de requisitos para prompts.
- `SelecaoDeCompetencias`, ajustadores, identificadores e sugestões ajustados.
- Versão incluída apenas com confirmação do candidato.
- Chamadas ao GPT com currículo anonimizado.
</requirements>

## Subtarefas

- [ ] 10.1 Criar o formatador único com testes de equivalência.
- [ ] 10.2 Anonimizar os pedidos ao GPT.
- [ ] 10.3 Ajustar seleção, ajustadores e identificadores.
- [ ] 10.4 Separar ajustes de redação e lacunas e tratar versão a confirmar.

## Detalhes de Implementação

Seguir `techspec-job-0048-e-geracao-curriculo.md` (Tech Spec E). Dependências: 9.0. Complexidade: high.

## Critérios de Sucesso

- A suíte atual da geração continua passando.
- Prompts contêm os blocos novos e nenhum dado pessoal.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários dos adaptadores; regressão em `tests/curriculo`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/`
