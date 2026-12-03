# Tarefa 6.0: Pré-análise da vaga: caso de uso PreAnalisarVaga e endpoint POST /v1/vagas/pre-analises

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Endpoint que aquece o cache da análise em segundo plano enquanto o candidato revisa a vaga, para a adaptação não pagar os ~55 s.

<requirements>
- `PreAnalisarVaga` em `vaga/service_layer/pre_analisar_vaga/` (service, dtos, validator) recebe a porta do analisador, nunca outro Service.
- `POST /v1/vagas/pre-analises` com corpo `{descricao_vaga}` responde `202 Accepted` e executa em segundo plano (`BackgroundTasks`).
- Descrição vazia: `422`. Sem sessão: `401`. CSRF como nos demais endpoints. Limite por pessoa no padrão de `LimitadorLeituraVagaEmMemoria`; excedido: `429` com o problema já usado.
- Falha da análise em segundo plano só gera `WARNING` no log, sem texto da vaga ou mensagem do erro.
- Usa o mesmo analisador com cache (1.0/2.0), de modo que uma adaptação pedida durante a análise espera a chamada em andamento.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [ ] 6.1 Testes vermelhos do caso de uso (aquece o cache; validação; falha não vaza) e do router (`202`, `422`, `401`, `429`, CSRF).
- [ ] 6.2 Implementar serviço, DTOs, validator, schema e rota (green).
- [ ] 6.3 Atualizar `job-sync.postman_collection.json`; refatorar e rodar a suíte de API.

## Detalhes de Implementação

Techspec: "Endpoints de API" (pré-análise) e "Decisões Principais" (202 em segundo plano). PRD: F3, RF10 a RF12.

Complexidade: medium. Dependências: 1.0, 2.0.

## Critérios de Sucesso

- Após a pré-análise, uma adaptação da mesma vaga mostra `cache=hit` no log.
- Falha ou limite da pré-análise nunca aparece como erro para o candidato.

## Testes da Tarefa

- [ ] Testes de `PreAnalisarVaga` e do router de vaga (`tests/entrypoints/api/test_routers.py`).
- [ ] Regressão: suíte de API.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/vaga/service_layer/pre_analisar_vaga/ (novo)`
- `src/jobsync/entrypoints/api/routers/vaga_router.py`
- `src/jobsync/entrypoints/api/schemas/`
- `src/jobsync/entrypoints/api/dependencies.py`
- `job-sync.postman_collection.json`
