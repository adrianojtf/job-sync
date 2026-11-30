# Tarefa 2.0: Proposta de encaixe: porta, caso de uso ProporEncaixeDeSkill e adapter da OpenAI

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

A IA propõe, por experiência marcada, uma responsabilidade existente em que a tecnologia caiba, com uma única chamada. O código valida cada proposta.

<requirements>
- Sem experiência marcada ou sem responsabilidades, devolve vazio sem chamar a IA.
- Descarta proposta com índice inexistente ou que reprove na guarda; o `original` vem sempre do dado enviado.
- No máximo uma proposta por experiência; falha da IA vira `SugestaoIAIndisponivel`.
- O texto vai anonimizado ao provedor de IA; `null` na resposta significa sem encaixe.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 2.1 Testes do serviço (fake da porta) e do adapter (cliente OpenAI mockado) (red).
- [ ] 2.2 Implementar porta, serviço, DTOs, validator e adapter (green).
- [ ] 2.3 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Interfaces Principais", "Regras do serviço de propostas" e "Pontos de Integração". PRD: RF 8 a 13.

Complexidade: medium. Dependências: 1.0.

## Critérios de Sucesso

- Sem experiência marcada ou sem responsabilidades, devolve vazio sem chamar a IA.
- Descarta proposta com índice inexistente ou que reprove na guarda; o `original` vem sempre do dado enviado.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes de `ProporEncaixeDeSkill` e de `EncaixadorDeSkillOpenAIClient`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/encaixador_de_skill_port.py (novo)`
- `src/jobsync/curriculo/service_layer/propor_encaixe_de_skill/ (novo)`
- `src/jobsync/curriculo/adapters/encaixador_de_skill_openai_client.py (novo)`
- `src/jobsync/curriculo/adapters/prompt_elucidacao.py`
