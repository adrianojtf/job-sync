# Tarefa 2.0: Normalizador de competências e correção de com_skills_nas_competencias

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Criar o `NormalizadorDeCompetencias` e fazer as skills das experiências passarem pela whitelist do JOB-0044 antes de entrarem em Competências.

<requirements>
- Forma canônica única de caixa e acentuação por item.
- Fusão de sinônimos usando `CatalogoDeEquivalencias` (Postgres e PostgreSQL, Kafka e Apache Kafka, APIs REST e RESTful APIs, variações de React). Acrescentar ao catálogo as entradas que faltarem.
- Descarte de item não técnico (domínio de negócio, soft skill, atividade de suporte). Item descartado vai para log e fica disponível para a revisão.
- `com_skills_nas_competencias` só aceita skill com evidência e passa pelo normalizador. Termo da vaga sem evidência nunca entra.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 2.1 Testes vermelhos do normalizador com os casos do currículo da Kron.
- [ ] 2.2 Testes vermelhos de `com_skills_nas_competencias` e de `SelecaoDeCompetencias` (skill não técnica, sem evidência, ordem).
- [ ] 2.3 Implementar normalizador e ampliar o catálogo.
- [ ] 2.4 Integrar em `_filtrar_competencias` e em `com_skills_nas_competencias`; refatorar e rodar a regressão.

## Detalhes de Implementação

RF1 a RF5. Techspec: "Interfaces Principais" e "Riscos Conhecidos" (lista de itens técnicos).

Complexidade: medium. Dependências: nenhuma.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/domain/normalizador_de_competencias.py (novo)`
- `curriculo/domain/selecao_de_competencias.py`
- `curriculo/domain/competencias.py`
- `curriculo/domain/rascunho_curriculo_adaptado.py`
- `shared_kernel/domain/catalogo_equivalencias.py`
- `tests/curriculo/test_selecao_de_competencias.py`
- `tests/curriculo/test_competencias.py`
