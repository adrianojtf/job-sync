# Resumo de Tarefas de Implementação da Veracidade e Qualidade do Currículo Adaptado (JOB-0053)

## Tarefas

- [x] 1.0 Contato, períodos localizados e metadados do PDF
- [x] 2.0 Normalizador de competências e correção de com_skills_nas_competencias
- [x] 3.0 Modelo do perfil: Skill com origem, CEFR, tipo, título, contato e migração 0008
- [x] 4.0 Idioma com nível mínimo e versão no analisador, no casador léxico e no ATS
- [ ] 5.0 Auditoria do currículo, pendências e endpoint de auditoria
- [ ] 6.0 Checkpoint do PDF e interface de pendências
- [ ] 7.0 Prompts e redação: sem métrica inventada, voz e tempo, alocação de conquistas
- [ ] 8.0 Adição rápida de skill mais segura
- [ ] 9.0 Título, orçamento de tamanho e projeto pessoal
- [ ] 10.0 Perguntas de elucidação para produtos, framework por cargo e versão

## Dependências

- 1.0, 2.0 e 3.0 não dependem de outra tarefa e podem andar em paralelo.
- 4.0 e 8.0 dependem da 3.0. 5.0 depende da 3.0 e da 4.0.
- 6.0, 7.0 e 9.0 dependem da 5.0. 10.0 depende da 3.0 e da 6.0.

## Detalhamento

| # | Título | Complexidade | Dependências | Testes Principais |
|---|--------|--------------|--------------|-------------------|
| 1.0 | Contato, períodos localizados e metadados do PDF | low | nenhuma | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 2.0 | Normalizador de competências e correção de com_skills_nas_competencias | medium | nenhuma | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 3.0 | Modelo do perfil: Skill com origem, CEFR, tipo, título, contato e migração 0008 | high | nenhuma | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 4.0 | Idioma com nível mínimo e versão no analisador, no casador léxico e no ATS | medium | 3.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 5.0 | Auditoria do currículo, pendências e endpoint de auditoria | high | 3.0, 4.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 6.0 | Checkpoint do PDF e interface de pendências | medium | 5.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 7.0 | Prompts e redação: sem métrica inventada, voz e tempo, alocação de conquistas | high | 5.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 8.0 | Adição rápida de skill mais segura | medium | 3.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 9.0 | Título, orçamento de tamanho e projeto pessoal | medium | 5.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
| 10.0 | Perguntas de elucidação para produtos, framework por cargo e versão | medium | 3.0, 6.0 | Ver a seção "Testes da Tarefa" do arquivo da task. |
