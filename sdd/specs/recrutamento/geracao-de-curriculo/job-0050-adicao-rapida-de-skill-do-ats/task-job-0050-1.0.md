# Tarefa 1.0: Domínio: modelos da proposta e a guarda reescrita_so_acrescenta_a_skill

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Cria os modelos `ExperienciaParaEncaixe` e `PropostaDeEncaixe` e a guarda que só aceita a reescrita que preserva o texto original e acrescenta a skill. Torna público `numeros_do_texto`.

<requirements>
- `reescrita_so_acrescenta_a_skill(original, reescrita, skill)` aplica as quatro condições da Tech Spec sobre o texto normalizado.
- `LIMITE_DE_PALAVRAS_NOVAS = 8`, contando as palavras da skill.
- `numeros_do_texto` público em `elucidacao.py`, sem mudar o comportamento da guarda da JOB-0049.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 1.1 Escrever `TestReescritaSoAcrescentaASkill` com tabela de casos (red).
- [ ] 1.2 Implementar modelos e guarda (green).
- [ ] 1.3 Refatorar e rodar os testes de `curriculo`.

## Detalhes de Implementação

Techspec: "Modelos de Dados" (guarda). PRD: RF 9.

Complexidade: low. Dependências: nenhuma.

## Critérios de Sucesso

- `reescrita_so_acrescenta_a_skill(original, reescrita, skill)` aplica as quatro condições da Tech Spec sobre o texto normalizado.
- `LIMITE_DE_PALAVRAS_NOVAS = 8`, contando as palavras da skill.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes da guarda: aceita com skill e poucas palavras; recusa sem a skill, com número novo, com palavra do original removida, fora de ordem e acima do limite.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/adicao_de_skill.py (novo)`
- `src/jobsync/curriculo/domain/elucidacao.py`
- `src/jobsync/tests/curriculo/test_adicao_de_skill.py (novo)`
