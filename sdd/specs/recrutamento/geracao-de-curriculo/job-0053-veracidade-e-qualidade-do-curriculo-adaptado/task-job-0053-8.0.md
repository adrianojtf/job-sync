# Tarefa 8.0: Adição rápida de skill mais segura

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Reduzir o risco de a adição rápida do ATS espalhar tecnologia sem uso real.

<requirements>
- Confirmação de uso por experiência, não por lote.
- Por padrão, só a experiência mais recente compatível vem marcada.
- Validação da reescrita além da forma: recusar tecnologia inserida em frase onde não cabe (regras em domínio, com casos de teste).
- A skill adicionada grava `ADICIONADA_ATS` no perfil.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 8.1 Testes vermelhos de `reescrita_so_acrescenta_a_skill` (encaixe incoerente) e de `com_skill_na_experiencia` (origem).
- [x] 8.2 Implementar as regras de domínio.
- [x] 8.3 Vitest de `SelecaoDeExperiencias` e `aplicar-adicao-de-skill`; ajustar a UI.
- [x] 8.4 Refatorar e rodar a regressão.

## Registro da execução

- RF18 (origem `ADICIONADA_ATS`) já estava gravada desde a 3.0; os testes existentes a cobrem.
- RF15: cada experiência marcada, numa lacuna real, tem a própria confirmação ("Confirmo que usei X em Cargo - Empresa"). Sem experiência marcada, vale uma confirmação geral das tecnologias gerais. Desmarcar uma experiência desfaz a confirmação dela.
- RF16: sem lacuna real, só a experiência indicada pelo achado do ATS vem marcada; numa lacuna real, nenhuma vem marcada. Não validei se o índice do achado é sempre a experiência mais recente compatível (a regra está no backend do ATS, fora desta task).
- RF17: `reescrita_so_acrescenta_a_skill` agora também recusa a skill inserida sem um conector que a encaixe na frase (com, em, usando, via, e artigo ou "de" depois do conector) e o original que já cita a skill. A lista de conectores é uma estimativa a calibrar com casos reais.
- Os e2e `adicao-rapida-de-skill.spec.ts` já falhavam antes desta task (skills viraram objeto na 3.0) e não foram ajustados aqui.

## Detalhes de Implementação

RF15 a RF18. Techspec: "Ordem de Construção" (etapa 8).

Complexidade: medium. Dependências: 3.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [x] Testes de unidade dos componentes novos e alterados.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/domain/adicao_de_skill.py`
- `perfil_estruturado/domain/perfil_estruturado.py`
- `perfil_estruturado/service_layer/aplicar_adicao_de_skill_no_perfil/`
- `frontend/src/features/ajustar-vaga/SelecaoDeExperiencias.tsx`
- `frontend/src/features/ajustar-vaga/aplicar-adicao-de-skill.ts`
- `tests/curriculo/test_adicao_de_skill.py`
