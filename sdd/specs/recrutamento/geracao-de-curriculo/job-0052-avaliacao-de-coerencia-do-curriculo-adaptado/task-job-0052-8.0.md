# Tarefa 8.0: Gabaritos de avaliação, calibração do limite, E2E e verificação final

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Calibrar o limite de atenção com casos reais, cobrir o fluxo completo em E2E e registrar o resultado final das metas.

<requirements>
- Gabaritos em `tests/avaliacao_analises`: rascunho fiel, experiência inventada e contradição de anos.
- Calibrar o limite de atenção e a confiança mínima para distinguir os casos; atualizar a constante do domínio e a tech spec.
- E2E em `frontend/e2e` com dublê da porta: avaliar, editar (desatualizada), reavaliar, indisponibilidade e acessibilidade.
- Medir a latência final e registrá-la contra a meta do PRD.
- Atualizar as questões em aberto do PRD e da tech spec.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 8.1 Criar gabaritos (feito) e rodar a avaliação manual conforme o `LEIA-ME.md` (pendente: exige `TYPESAFE_API_KEY`; ver `resultados-calibracao-coerencia.md`).
- [x] 8.2 Escrever e rodar os E2E em Playwright.
- [x] 8.3 Rodar as suítes completas (backend e frontend) e registrar o resultado.

## Detalhes de Implementação

Techspec: "Testes de avaliação de qualidade" e "Riscos Conhecidos". PRD: "Métricas de sucesso" e "Questões em Aberto".

Complexidade: medium. Dependências: 7.0.

## Critérios de Sucesso

- O limite calibrado separa o rascunho fiel do inventado nos gabaritos.
- A latência medida está registrada contra a meta do PRD.
- Suítes completas sem regressão.

## Testes da Tarefa

- [x] Playwright em `frontend/e2e`.
- [x] Suíte completa do backend e do frontend.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/tests/avaliacao_analises/`
- `frontend/e2e/`
- `src/jobsync/curriculo/domain/avaliacao_coerencia.py`
- `sdd/specs/recrutamento/geracao-de-curriculo/job-0052-avaliacao-de-coerencia-do-curriculo-adaptado/`
