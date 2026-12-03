# Prompt para iniciar a execução das tasks da JOB-0051

Cole o bloco abaixo como primeira mensagem de uma sessão nova, aberta no repositório `adrianojtf/job-sync`.

```text
Execute as tasks da JOB-0051 (desempenho da adaptação de currículo e da análise ATS), na ordem do resumo, uma de cada vez, em TDD, com um commit por task.

## 1. Obter os documentos (eles ainda não estão na main)

A especificação está na branch `claude/lucid-thompson-yjc398`. Traga-a para a sua branch, por merge e sem push forçado:

  git fetch origin claude/lucid-thompson-yjc398 && git merge --no-edit FETCH_HEAD

Os arquivos ficam em `sdd/specs/recrutamento/geracao-de-curriculo/job-0051-desempenho-adaptacao-curriculo-e-ats/`:
prd-job-0051.md, techspec-job-0051.md, resumo-tasks-job-0051.md e task-job-0051-1.0.md a 9.0.md.
Leia o PRD, a Tech Spec e o resumo de tasks inteiros antes de começar. Leia também AGENTS.md e `.windsurf/rules/`.

## 2. Regras

- Siga AGENTS.md: faça só o que as tasks pedem, confira o pacote de cada classe antes de importar e procure os arquivos pelo caminho raiz do projeto.
- TDD (vermelho, verde, refatorar). Não pule o teste vermelho.
- Um commit por task concluída, com mensagem em português descrevendo a entrega. Marque a task como [x] no resumo e nas subtarefas no mesmo commit.
- Se o repositório tiver as skills `executar-task` e `executar-tasks-e-commitar` (`.devin/skills/`), use-as. Senão, siga este fluxo manualmente.
- Antes de qualquer push, comentário ou edição de PR, verifique o estado do PR da branch (AGENTS.md, seção Pull Requests). Se estiver fechado ou mergeado, não o altere: atualize a branch com a main por merge e crie um PR novo só com o que falta. PR novo nasce como rascunho. Não faça push forçado.
- Não invente números de desempenho. Medições reais precisam das chaves da OpenAI e do Jev; sem elas, entregue o código e marque a medição como pendente de execução humana (tasks 3.0, 8.0 e 9.0).
- Nunca peça nem escreva chaves no chat. Se precisar de uma chave, use o fluxo seguro de credenciais da sessão. Se um host for bloqueado pela rede, proponha liberar só aquele host.

## 3. Ambiente (armadilhas conhecidas)

- `pip install -r requirements-backend.txt` pode falhar ao compilar `sgmllib3k` (dependência do `feedparser`). Instale os pacotes um a um: psycopg[binary], psycopg_pool, httpx, fastapi, openai, typesafe-sdk, pdfplumber, reportlab, python-dotenv, beautifulsoup4, feedparser (ou ignore o erro dele se os testes não o exigirem), argon2-cffi, PyJWT[crypto] e import-linter.
- Rode os testes com `python -m pytest src/jobsync/tests -q -p no:cacheprovider` (a raiz do `pytest.ini` já define o pythonpath).
- Arquitetura: `PYTHONPATH=src lint-imports` deve manter os 3 contratos (ciclos entre domínios, camadas dentro de cada domínio, domain não importa camadas superiores).
- Frontend: `cd frontend && npm ci && npm test` (Vitest); lint e typecheck conforme `package.json`; e2e com Playwright se o ambiente permitir.
- LINHA DE BASE: antes de alterar qualquer coisa, rode a suíte e anote quantos testes falham e quais. Em uma sessão anterior, com dependências instaladas de forma parcial, havia 43 falhas que vinham só do ambiente (a maioria dos testes de router da API). Refaça a sua linha de base e compare depois de cada task: nenhuma falha nova é aceitável.

## 4. Ordem de execução

Ordem sugerida: 1.0, 2.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0. A 3.0 (spike) pode ser feita a qualquer momento e não bloqueia as outras.
Independentes: 1.0, 3.0 e 4.0. Dependências: 2.0 precisa da 1.0; 5.0 e 8.0 da 4.0; 6.0 da 1.0 e 2.0; 7.0 da 6.0; 9.0 fecha tudo.
Para cada task: leia o arquivo da task, escreva o resumo (contexto do PRD, requisitos da Tech Spec, dependências e riscos), escreva os testes vermelhos, implemente, refatore, rode os testes da task e a regressão do contexto afetado, e só então commite.

## 5. Decisões já tomadas (não reabrir sem motivo)

- Cache da análise da vaga: 20 minutos (1200 s), até 128 vagas, em memória por processo.
- Teto de 6 chamadas de IA simultâneas por processo (JOBSYNC_MAX_CHAMADAS_IA=6).
- O `TypeSafeClient` pode ser compartilhado entre threads (documentação oficial do SDK em https://docs.typesafe.ai/sdk/python/usage/advanced.md).
- Sugestões do ATS em lotes de 7 requisitos, só quando há mais de 8 faltantes; 0 desliga.
- As avaliações Jev ficam como estão (somam menos de 2 s); não separe endpoints para elas.
- O pré-aquecimento é POST /v1/vagas/pre-analises com 202 em segundo plano.
- Premissas ainda abertas no PRD: o código Jira real (JOB-0051 é premissa), as metas de tempo, o limite de taxa contratado e planos de vários processos. Se alguma impedir uma task, pare e pergunte.

## 6. Ao terminar

Faça o push para a branch da sessão (após checar o estado do PR) e entregue um resumo: tasks concluídas, resultados dos testes comparados com a linha de base, pendências (medições reais, validação dos lotes lado a lado) e as questões em aberto do PRD que ainda dependem de mim.
```

## Notas para quem abre a sessão

- Ela precisa ter acesso ao repositório `adrianojtf/job-sync`. Para as medições reais da task 3.0, da 8.0 (validação dos lotes) e da 9.0, a sessão precisa também das chaves `OPENAI_API_KEY` e `TYPESAFE_API_KEY` (fornecidas pelo fluxo seguro de credenciais) e da rede liberada para `api.openai.com` e `api.typesafe.ai`.
- A ordem pode ser paralelizada em várias sessões: uma para 1.0 e 2.0, outra para 4.0, 5.0 e 8.0. Nesse caso, combine quem toca `dependencies.py` e `service.py` para evitar conflito de merge.
