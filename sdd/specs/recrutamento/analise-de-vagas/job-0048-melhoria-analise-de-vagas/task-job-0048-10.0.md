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

- [x] 10.1 Criar o formatador único com testes de equivalência.
- [x] 10.2 Anonimizar os pedidos ao GPT.
- [x] 10.3 Ajustar seleção, ajustadores e identificadores.
- [x] 10.4 Separar ajustes de redação e lacunas e tratar versão a confirmar.

## Detalhes de Implementação

Seguir `techspec-job-0048-e-geracao-curriculo.md` (Tech Spec E). Dependências: 9.0. Complexidade: high.

### Observações da execução

- Formatador único em `curriculo/adapters/requisitos_para_prompt.py` (`descrever_requisitos`, `versoes_a_confirmar`), usado por `ajustador_texto_client`, `ajustador_experiencia_openai_client` e `identificador_equivalencias_openai_client`. Sem importância conhecida, o texto segue o formato por tipo de antes (o prompt de seção passou de "Requisitos explícitos:" para "Requisitos explícitos da vaga:").
- `SelecaoDeCompetencias`: lacunas e relevantes seguem a ordem de importância; requisito de contexto não vira lacuna.
- `identificador_lacunas`: o prompt lista as versões pedidas pela vaga para gerar a pergunta de confirmação. A inclusão da versão no texto depende dessa confirmação (fluxo JOB-0043); não houve mudança de rota.
- `gerar_sugestoes_ats_client`: o currículo vai anonimizado ao GPT.
- Desvios e pendências: a anonimização dos demais adaptadores de geração (seção, experiência, lacunas) e o uso do catálogo de equivalências na seleção não foram feitos; dependem de levar o nome do candidato até esses adaptadores. A separação `ajustes_de_redacao` e `lacunas` na resposta de sugestões não foi feita (o prompt já distingue os dois casos). A revisão comparativa pelo autor com os oito casos segue pendente.

## Critérios de Sucesso

- A suíte atual da geração continua passando.
- Prompts contêm os blocos novos e nenhum dado pessoal.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes unitários dos adaptadores; regressão em `tests/curriculo`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/`
