# Tarefa 9.0: Corrigir a gravação das tecnologias gerais em AplicarElucidacaoNoPerfil (JOB-0049)

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

O caso de uso da JOB-0049 adiciona a skill à experiência do perfil, mas não a leva às tecnologias gerais. Hoje elas só se atualizam no próximo salvamento da tela de perfil.

<requirements>
- `AplicarElucidacaoNoPerfil` chama `com_tecnologias_das_experiencias()` antes de salvar.
- Sem skill nova, o perfil salvo não muda; com a gravação desligada, nada é gravado.
- Teste que reproduz o defeito antes da correção.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 9.1 Escrever o teste que falha: skill gravada e ausente das tecnologias gerais (red).
- [ ] 9.2 Corrigir o caso de uso (green).
- [ ] 9.3 Rodar os testes de `perfil_estruturado` e de API.

## Detalhes de Implementação

Techspec da JOB-0050: "Riscos Conhecidos" (lacuna da JOB-0049) e questão em aberto 4.

Complexidade: low. Dependências: nenhuma.

## Critérios de Sucesso

- `AplicarElucidacaoNoPerfil` chama `com_tecnologias_das_experiencias()` antes de salvar.
- Sem skill nova, o perfil salvo não muda; com a gravação desligada, nada é gravado.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Teste de `AplicarElucidacaoNoPerfil` com as tecnologias gerais.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/perfil_estruturado/service_layer/aplicar_elucidacao_no_perfil/service.py`
- `src/jobsync/tests/perfil_estruturado/test_aplicar_elucidacao_no_perfil_service.py`
