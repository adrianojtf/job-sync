# Tarefa 9.0: Front: configuração de gravação no perfil

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Opção na tela de perfil para definir se o conteúdo novo é gravado nele.

<requirements>
- Toggle em Meu perfil, ligado por padrão.
- O valor é salvo e lido com o perfil.
- Acessível por teclado e leitor de tela.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 9.1 Testes da tela e do formulário (red).
- [ ] 9.2 Implementar o toggle e o mapeamento da API (green).
- [ ] 9.3 Rodar `npm test`.

## Detalhes de Implementação

Techspec: "Endpoints de API" (perfil). PRD: RF 23.

Complexidade: low. Dependências: 4.0.

## Critérios de Sucesso

- Toggle em Meu perfil, ligado por padrão.
- O valor é salvo e lido com o perfil.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Vitest de `PerfilPage` e `formulario-perfil`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `frontend/src/features/perfil/`
- `frontend/src/api/http-api-client.ts`
