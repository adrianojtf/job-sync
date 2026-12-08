# Tarefa 3.0: Modelo do perfil: Skill com origem, CEFR, tipo, título, contato e migração 0008

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Evoluir o perfil estruturado com os campos que as regras de veracidade precisam, sem perder dados existentes.

<requirements>
- `Skill(nome, origem)` com `OrigemSkill` (`INFORMADA`, `EXTRAIDA`, `ADICIONADA_ATS`); `ExperienciaProfissional.skills` passa a `tuple[Skill, ...]`, com duplicata decidida pela forma canônica.
- `TipoExperiencia` (`EMPREGO`, `PROJETO_PESSOAL`) e `produtos` por experiência.
- `titulo_profissional`, `contato` no `PerfilEstruturado` e `Idioma.nivel_cefr` opcional; `NivelIdioma` permanece, sem conversão automática.
- Migração `0008_perfil_qualidade_curriculo.sql` e serialização que lê o formato antigo (lista de textos) e o novo. Dado legado vira `EXTRAIDA`, `EMPREGO` e CEFR nulo.
- Rotas, schemas e tipos do frontend (`gerar-tipos.mjs`) aceitam os campos novos.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 3.1 Testes vermelhos de domínio (Skill, tipo, CEFR, duplicata) e de serialização legada.
- [ ] 3.2 Implementar entidades, repositório e migração.
- [ ] 3.3 Adaptar extrator, completador de blocos, `montar_curriculo_do_perfil_estruturado_service`, `com_skill_na_experiencia` e `com_tecnologias_das_experiencias`.
- [ ] 3.4 Rotas, schemas e tipos; campos novos nas telas do perfil.
- [ ] 3.5 Refatorar e rodar a regressão do contexto `perfil_estruturado`.

## Detalhes de Implementação

RF18, RF22, RF24, RF25, RF28. Techspec: "Modelos de Dados" e "Riscos Conhecidos" (migração).

Complexidade: high. Dependências: nenhuma.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `perfil_estruturado/domain/perfil_estruturado.py`
- `perfil_estruturado/domain/blocos_experiencia.py`
- `perfil_estruturado/adapters/perfil_estruturado_repository_impl.py`
- `perfil_estruturado/domain/montar_curriculo_do_perfil_estruturado_service.py`
- `shared_kernel/adapters/persistence/migracoes/0008_perfil_qualidade_curriculo.sql (novo)`
- `shared_kernel/domain/nivel_cefr.py (novo)`
- `entrypoints/api/routers/perfil_estruturado_router.py`
- `frontend/src/features/perfil/`
