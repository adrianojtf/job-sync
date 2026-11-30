# Tarefa 5.0: Elucidação no back-end: portas, serviços, adapters, guarda de números e dois endpoints

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Gera as perguntas de um achado e redige o texto a partir da resposta, com a guarda de veracidade em código.

<requirements>
- `POST /curriculos/elucidacoes` devolve perguntas; a de conquista mensurável é opcional e só em `RESPONSABILIDADE`.
- `POST /curriculos/elucidacoes/rascunhos` devolve `ItemElucidado` (um ou mais destinos).
- Número no texto sem origem na resposta ou na experiência é descartado e registrado em log.
- Tecnologia citada e ausente das skills vira item `SKILL` proposto.
- Falha de IA devolve resposta vazia, sem derrubar a edição.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 5.1 Testes de domínio, serviços e adapters com fakes (red).
- [ ] 5.2 Implementar portas, serviços, adapters e fakes (green).
- [ ] 5.3 Expor endpoints e composição em `dependencies.py`.
- [ ] 5.4 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Interfaces Principais", "Modelos de Dados" e "Pontos de Integração". PRD: RF 11 a 19.

Complexidade: high. Dependências: 1.0.

## Critérios de Sucesso

- `POST /curriculos/elucidacoes` devolve perguntas; a de conquista mensurável é opcional e só em `RESPONSABILIDADE`.
- `POST /curriculos/elucidacoes/rascunhos` devolve `ItemElucidado` (um ou mais destinos).
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes dos serviços, dos adapters (cliente OpenAI falso) e dos routers.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/elucidacao.py (novo)`
- `src/jobsync/curriculo/service_layer/gerar_perguntas_de_elucidacao/ (novo)`
- `src/jobsync/curriculo/service_layer/redigir_elucidacao/ (novo)`
- `src/jobsync/curriculo/adapters/ (adapters novos)`
- `src/jobsync/entrypoints/api/dependencies.py`
