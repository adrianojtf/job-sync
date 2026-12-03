# Prompt para iniciar a execução das tasks do JOB-0052

Cole o bloco abaixo como primeira mensagem de uma sessão nova, aberta no repositório `adrianojtf/job-sync`.

```text
Execute as tasks do JOB-0052 (avaliação de coerência do currículo adaptado, botão "Avaliar" na tela de revisão), na ordem do resumo, uma de cada vez, em TDD, com um commit por task.

## 1. Obter os documentos (ainda não estão na main)

A especificação está na branch `claude/inspiring-pasteur-dz4vhl`. Traga-a para a sua branch, por merge e sem push forçado:

  git fetch origin claude/inspiring-pasteur-dz4vhl && git merge --no-edit FETCH_HEAD

Os arquivos ficam em `sdd/specs/recrutamento/geracao-de-curriculo/job-0052-avaliacao-de-coerencia-do-curriculo-adaptado/`:
prd-job-0052.md, techspec-job-0052.md, resumo-tasks-job-0052.md e task-job-0052-1.0.md a 8.0.md.
Leia o PRD, a Tech Spec e o resumo de tasks inteiros antes de começar. Leia também AGENTS.md e `.windsurf/rules/`.

## 2. Regras

- Siga AGENTS.md: faça só o que as tasks pedem, confira o pacote de cada classe antes de importar e procure os arquivos pelo caminho raiz do projeto.
- TDD (vermelho, verde, refatorar). Não pule o teste vermelho.
- Um commit por task concluída, com mensagem em português descrevendo a entrega. Marque a task como [x] no resumo e as subtarefas no arquivo da task, no mesmo commit.
- Se o repositório tiver as skills `executar-task` e `executar-tasks-e-commitar` (`.devin/skills/`), use-as. Senão, siga este fluxo manualmente.
- Antes de qualquer push, comentário ou edição de PR, verifique o estado do PR da branch (AGENTS.md, seção Pull Requests). Se estiver fechado ou mergeado, não o altere: atualize a branch com a main por merge e crie um PR novo só com o que falta. PR novo nasce como rascunho. Não faça push forçado. Não crie PR sem eu pedir.
- Não invente números de latência. A medição real (task 1.0, e a final na 8.0) precisa das chaves da OpenAI e do Jev; sem elas, entregue o script e marque a medição como pendente de execução humana.
- Nunca peça nem escreva chaves no chat. Se precisar de uma chave, use o fluxo seguro de credenciais da sessão. Se um host for bloqueado pela rede, proponha liberar só aquele host.

## 3. Ambiente (armadilhas conhecidas)

- `pip install -r requirements-backend.txt` pode falhar ao compilar `sgmllib3k` (dependência do `feedparser`). Instale os pacotes um a um: psycopg[binary], psycopg_pool, httpx, fastapi, openai, typesafe-sdk, pdfplumber, reportlab, python-dotenv, beautifulsoup4, feedparser (ou ignore o erro dele se os testes não o exigirem), argon2-cffi, PyJWT[crypto] e import-linter.
- Rode os testes com `python -m pytest src/jobsync/tests -q -p no:cacheprovider`.
- Arquitetura: `PYTHONPATH=src lint-imports` deve manter os contratos (ciclos entre domínios, camadas dentro de cada domínio, domain não importa camadas superiores).
- Frontend: `cd frontend && npm ci && npm test` (Vitest); lint e typecheck conforme `package.json`; e2e com Playwright se o ambiente permitir.
- LINHA DE BASE: antes de alterar qualquer coisa, rode a suíte e anote quantos testes falham e quais. Com dependências instaladas de forma parcial, já houve falhas que vinham só do ambiente (a maioria em testes de router da API). Compare com a sua linha de base depois de cada task: nenhuma falha nova é aceitável.

## 4. Ordem de execução

Ordem sugerida: 1.0 e 2.0 (independentes entre si), 3.0, 4.0, 5.0, 6.0, 7.0, 8.0.
Dependências: 3.0 precisa da 2.0 (a 1.0 só refina as rubricas); 4.0 da 2.0 e 3.0; 5.0 da 4.0; 6.0 da 5.0; 7.0 da 6.0; 8.0 da 7.0.
Para cada task: leia o arquivo da task, resuma o contexto (PRD, Tech Spec, dependências e riscos), escreva os testes vermelhos, implemente, refatore, rode os testes da task e a regressão do contexto afetado, e só então commite.

## 5. Decisões já tomadas (não reabrir sem motivo)

- Jev é o juiz (rubricas `PerguntaScore` de 5 níveis); o OpenAI com justificativas por trecho fica para a fase 2.
- Avaliação por seção: resumo, cada experiência, competências e o rascunho inteiro (N+3 chamadas), em paralelo no `ExecutorDeTarefas`.
- O rascunho vai no corpo da requisição; o perfil é lido no servidor. Rascunhos vindos só de PDF ficam fora do MVP.
- Score baixo nunca bloqueia nada. A ação sugerida é texto fixo por dimensão, sem IA.
- Falha de qualquer seção derruba a avaliação inteira (sem resultado parcial). Sem cache e sem persistência no MVP.
- O texto enviado ao provedor passa pela anonimização existente; nenhum texto do currículo vai para log.
- Valores provisórios, a calibrar na task 8.0: limite de atenção (score abaixo de 60) e meta de latência (p95 abaixo de 15 s). Foram estimativas, não medições.
- Questões ainda abertas no PRD e na Tech Spec: cache de resultado idêntico, resultado parcial e ação sugerida específica por seção. Se alguma impedir uma task, pare e pergunte.

## 6. Ao terminar

Faça o push para a branch da sessão (após checar o estado do PR) e entregue um resumo: tasks concluídas, resultados dos testes comparados com a linha de base, pendências (medições reais) e as questões em aberto que ainda dependem de mim.
```

## Notas para quem abre a sessão

- A sessão precisa de acesso ao repositório `adrianojtf/job-sync`. Para as medições reais das tasks 1.0 e 8.0, precisa também de `TYPESAFE_API_KEY` (pelo fluxo seguro de credenciais) e da rede liberada para o host do Jev.
- Dá para paralelizar em duas sessões: uma para 1.0 (spike) e outra para 2.0 a 5.0. Combine quem altera `dependencies.py` e `curriculo_router.py` para evitar conflito de merge.
