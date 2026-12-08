# Tarefa 10.0: Perguntas de elucidação para produtos, framework por cargo e versão

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Completar o perfil com perguntas ao usuário, sem inferir nenhum dado.

<requirements>
- Perguntas para produtos e sistemas nomeados, framework do cargo atual e versão de tecnologia, reaproveitando o fluxo do JOB-0043.
- A resposta só entra no perfil e no currículo após a confirmação do usuário.
- Respostas de skill gravam a origem `INFORMADA`.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 10.1 Testes vermelhos dos geradores de pergunta e da aplicação no perfil.
- [x] 10.2 Implementar perguntas e aplicação (respeitando `gravar_elucidacoes_no_perfil`).
- [x] 10.3 UI no bloco de pendências; Vitest e E2E.
- [x] 10.4 Refatorar, rodar a regressão e a verificação final (`lint-imports`, suíte completa, front).

## Registro da execução

- Escopo: RF28 e RF29. Os itens RF21 e RF25 a RF27 (períodos no idioma alvo, contato, LinkedIn, metadados do PDF) são da task 1.0; a 10.0 não os toca.
- Decisão: as perguntas de completude são determinísticas e não usam IA. Não reaproveitei o gerador de perguntas por IA do JOB-0043: aquele fluxo parte de um achado do ATS, e estas perguntas saem do perfil e da vaga. O que reaproveitei do JOB-0043 foi o padrão de gravação (`gravar_elucidacoes_no_perfil`, uma gravação por chamada, sem gravação parcial).
- Regras (`curriculo/domain/completude_do_perfil.py`):
  - Produtos: uma pergunta por experiência de emprego sem produtos informados, nas 3 primeiras (estimativa a calibrar). Projeto pessoal não gera pergunta.
  - Framework do cargo atual: só para a experiência em andamento ("Atual", "Presente") sem nenhuma skill. Período ilegível não gera pergunta.
  - Versão: uma pergunta por tecnologia que a vaga pede com versão e o perfil não cita (`VERSAO_NAO_CITADA`), na primeira experiência que cita a tecnologia. Sem experiência que a cite, não há pergunta: a versão não cria skill que o usuário não atestou.
  - O texto da pergunta nomeia a tecnologia e nunca sugere um valor.
- Gravação (`AplicarCompletudeNoPerfil`): exige `confirmado: true` (422 sem ele) e respeita `gravar_elucidacoes_no_perfil`. Produtos entram sem repetição. O framework entra como skill com origem `INFORMADA`. A versão troca a skill existente por "Java 17", na mesma posição, com origem `INFORMADA`. As skills novas entram nas tecnologias gerais.
- API: `POST /v1/curriculos/perguntas-de-completude` (local, sem IA) e `POST /v1/perfil-estruturado/{perfil}/completudes`. `ExperienciaParaAvaliacao` ganhou `produtos`.
- UI: `CompletarPerfil` dentro do bloco "pontos para conferir". O botão "Gravar no perfil" só habilita com resposta, e nada é enviado antes do clique. Com a gravação desligada no perfil, a tela avisa que nada foi gravado e mantém o texto digitado.
- Limitação: a resposta entra no currículo na próxima adaptação, não no rascunho em edição (RF29: só depois da confirmação). A versão "Java 17" não substitui "Java" em `tecnologias` gerais: as duas ficam listadas.
- Limitação: o limite de 3 perguntas de produtos e a regra "cargo atual" por período em andamento são estimativas.

## Detalhes de Implementação

RF28, RF29. Techspec: "Ordem de Construção" (etapa 10).

Complexidade: medium. Dependências: 3.0, 6.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [x] Testes de unidade dos componentes novos e alterados.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/domain/completude_do_perfil.py (novo)`
- `curriculo/service_layer/gerar_perguntas_de_completude/ (novo)`
- `perfil_estruturado/service_layer/aplicar_completude_no_perfil/ (novo)`
- `frontend/src/features/ajustar-vaga/CompletarPerfil.tsx (novo)`
- `frontend/e2e/completude-do-perfil.spec.ts (novo)`
