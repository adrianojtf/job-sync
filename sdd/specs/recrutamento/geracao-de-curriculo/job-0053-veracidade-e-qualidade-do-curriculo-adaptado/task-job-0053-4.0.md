# Tarefa 4.0: Idioma com nível mínimo e versão no analisador, no casador léxico e no ATS

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Fazer o ATS comparar o nível de idioma e gerar pendência de versão, sem arredondar o nível do usuário.

<requirements>
- `RequisitoTecnico.nivel_minimo` (CEFR), preenchido pelo analisador só quando o anúncio o declara ("Inglês B2"); serializador atualizado.
- `CasadorLexico._avaliar_idioma` compara o nível do perfil com o mínimo. Citar o idioma sem atingir o nível não conta como cobertura.
- Alertas novos: `IDIOMA_ABAIXO_DO_NIVEL` (crítico) e `IDIOMA_SEM_NIVEL_CEFR` (atenção). Idioma sem nível exigido continua como hoje.
- Pendência de versão: requisito com versão e perfil sem versão citada (reaproveitar `versoes_a_confirmar`).
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 4.1 Testes vermelhos: "Inglês — Intermediário" contra B2, perfil sem CEFR, idioma sem nível exigido, versão não citada.
- [ ] 4.2 Implementar campo, prompt do analisador, serializador, casador e alertas.
- [ ] 4.3 Refatorar e rodar a regressão de `ats_score` e `vaga`.

## Detalhes de Implementação

RF11, RF12. Techspec: "Regras de auditoria" (códigos de idioma e versão) e "Modelos de Dados".

Complexidade: medium. Dependências: 3.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `vaga/domain/analise_vaga.py`
- `vaga/adapters/job_description_analyzer_client.py`
- `vaga/adapters/serializador_analise.py`
- `ats_score/domain/casamento_lexico.py`
- `ats_score/domain/calculador_de_nota.py`
- `curriculo/adapters/requisitos_para_prompt.py`
- `tests/ats_score/`
- `tests/vaga/`
