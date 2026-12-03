# Tarefa 2.0: Composição: singletons de processo, timeouts do cliente OpenAI e logging central

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Hoje `entrypoints/api/dependencies.py` cria `ClienteOpenAI`, `ClienteJev` e o analisador de vaga a cada requisição (sem reaproveitar conexão nem cache). Esta tarefa cria uma instância por processo, com timeout e retry explícitos, e centraliza a configuração de log.

<requirements>
- O analisador de vaga com cache (1.0) é uma instância única por processo e é a mesma usada por `AdaptarCurriculoParaVaga` e por `AnalisarAtsVaga`.
- `ClienteOpenAI` e `ClienteJev` viram instâncias de processo (`lru_cache`, padrão já usado em `dependencies.py`); o `TypeSafeClient` pode ser compartilhado entre threads (documentação oficial, ver techspec, Pontos de Integração).
- `ClienteOpenAI` aceita timeout e retries (`OPENAI_TIMEOUT_S`=120, `OPENAI_MAX_RETRIES`=2) e os repassa ao SDK; valores inválidos geram erro claro.
- Variáveis lidas: `JOBSYNC_CACHE_ANALISE_VAGA_TTL_S`=1200 e `JOBSYNC_CACHE_ANALISE_VAGA_MAX`=128, com padrões documentados em `.env.example`.
- Falta de chave (`ValueError`) continua tratada como hoje: o Jev ausente degrada para "indisponível", sem derrubar a API.
- Logging central em `entrypoints/api/main.py` (formato inclui o nome da thread); remover o `logging.basicConfig` do serviço de adaptação.
- Nenhum comportamento de negócio muda.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [ ] 2.1 Testes vermelhos: `ClienteOpenAI` repassa timeout e retries; valores inválidos; `dependencies` devolve o mesmo analisador para os dois casos de uso; singletons repetem a instância; ausência de chave degrada como hoje.
- [ ] 2.2 Implementar timeouts, singletons e configuração de log (green).
- [ ] 2.3 Atualizar `.env.example`; refatorar e rodar a suíte da API.

## Detalhes de Implementação

Techspec: "Pontos de Integração", "Modelos de Dados" (variáveis) e "Monitoramento e Observabilidade". PRD: RF4, RF18.

Complexidade: medium. Dependências: 1.0.

## Critérios de Sucesso

- Duas requisições seguidas no mesmo processo reaproveitam o mesmo cliente e o mesmo cache.
- A suíte de API continua com o mesmo resultado da linha de base.

## Testes da Tarefa

- [ ] Testes de `ClienteOpenAI` e de `dependencies`.
- [ ] Regressão: `tests/entrypoints/api` e `tests/shared_kernel`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/entrypoints/api/dependencies.py`
- `src/jobsync/entrypoints/api/main.py`
- `src/jobsync/shared_kernel/adapters/cliente_openai_client.py`
- `src/jobsync/shared_kernel/adapters/cliente_jev_client.py`
- `src/jobsync/curriculo/service_layer/adaptar_curriculo_para_vaga/service.py (remover basicConfig)`
- `.env.example`
