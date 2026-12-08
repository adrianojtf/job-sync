# Prompt para iniciar a execução das tasks do JOB-0053

Cole o bloco abaixo como primeira mensagem de uma sessão nova, aberta no repositório `adrianojtf/job-sync`.

```text
Execute as tasks do JOB-0053 (veracidade e qualidade do currículo adaptado: competências limpas, pendências antes do PDF, idioma com nível, conquistas sem repetição, título, contato e metadados), na ordem do resumo, uma de cada vez, em TDD, com um commit por task.

## 1. Obter os documentos

A especificação está no PR de rascunho da branch `claude/compassionate-curie-d21ul0` (ou na main, se já tiver sido mergeado). Antes, verifique o estado do PR (AGENTS.md, seção Pull Requests). Se a spec ainda não estiver na main, traga a branch para a sua, por merge e sem push forçado:

  git fetch origin claude/compassionate-curie-d21ul0 && git merge --no-edit FETCH_HEAD

Os arquivos ficam em `sdd/specs/recrutamento/geracao-de-curriculo/job-0053-veracidade-e-qualidade-do-curriculo-adaptado/`:
prd-job-0053.md, techspec-job-0053.md, resumo-tasks-job-0053.md e task-job-0053-1.0.md a 10.0.md.
Leia o PRD, a Tech Spec e o resumo de tasks inteiros antes de começar. Leia também AGENTS.md e `.windsurf/rules/`.

## 2. Regras

- Siga AGENTS.md: faça só o que as tasks pedem, confira o pacote de cada classe antes de importar e procure os arquivos pelo caminho raiz do projeto.
- TDD (vermelho, verde, refatorar). Não pule o teste vermelho.
- Um commit por task concluída, com mensagem em português descrevendo a entrega. Marque a task como [x] no resumo e as subtarefas no arquivo da task, no mesmo commit.
- Se o repositório tiver as skills `executar-task` e `executar-tasks-e-commitar` (`.devin/skills/`), use-as. Senão, siga este fluxo manualmente.
- Antes de qualquer push, comentário ou edição de PR, verifique o estado do PR da branch. Se estiver fechado ou mergeado, não o altere: atualize a branch com a main por merge e crie um PR novo só com o que falta. PR novo nasce como rascunho. Não faça push forçado.
- Regras de veracidade ficam em código de domínio, determinísticas. Não confie só no prompt.
- O sistema nunca inventa nem infere dado do usuário: produto, framework, versão, nível de idioma, métrica, data, cargo ou empresa.
- Nunca peça nem escreva chaves no chat. Se precisar de uma chave, use o fluxo seguro de credenciais da sessão. Se um host for bloqueado pela rede, proponha liberar só aquele host.
- Nenhum texto de currículo vai para log.

## 3. Ambiente (armadilhas conhecidas)

- `pip install -r requirements-backend.txt` pode falhar ao compilar `sgmllib3k` (dependência do `feedparser`). Instale os pacotes um a um: psycopg[binary], psycopg_pool, httpx, fastapi, openai, typesafe-sdk, pdfplumber, reportlab, pypdf, python-dotenv, beautifulsoup4, feedparser (ou ignore o erro dele se os testes não o exigirem), argon2-cffi, PyJWT[crypto] e import-linter.
- Rode os testes com `python -m pytest src/jobsync/tests -q -p no:cacheprovider`.
- Arquitetura: `PYTHONPATH=src lint-imports` deve manter os contratos.
- Frontend: `cd frontend && npm ci && npm test` (Vitest); lint e typecheck conforme `package.json`; e2e com Playwright se o ambiente permitir. Os tipos da API são regenerados com `frontend/scripts/gerar-tipos.mjs`.
- LINHA DE BASE: antes de alterar qualquer coisa, rode a suíte e anote quantas falhas existem e quais. Compare depois de cada task: nenhuma falha nova é aceitável.
- `pdftotext` (poppler) é usado nos testes de PDF; confirme que está instalado.

## 4. Ordem de execução

Ordem sugerida: 1.0, 2.0 e 3.0 (independentes entre si), 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0.
Dependências: 4.0 e 8.0 precisam da 3.0; 5.0 da 3.0 e 4.0; 6.0, 7.0 e 9.0 da 5.0; 10.0 da 3.0 e 6.0.
Para cada task: leia o arquivo da task, resuma o contexto (PRD, Tech Spec, dependências e riscos), escreva os testes vermelhos, implemente, refatore, rode os testes da task e a regressão do contexto afetado, e só então commite.
Paralelização possível em duas sessões: uma com 1.0 e 2.0, outra com 3.0 e 4.0. Combine quem altera `curriculo_router.py` e `rascunho_curriculo_adaptado.py` para evitar conflito.

## 5. Decisões já tomadas (não reabrir sem motivo)

- O PDF exige reconhecimento das pendências críticas ("gerar mesmo assim"); não há bloqueio total. Pendência de atenção nunca bloqueia.
- O título vem do cargo-alvo, é editável e o usuário o confirma antes do PDF. Nunca declara cargo não exercido.
- O nível de idioma em CEFR é informado pelo usuário no perfil. O sistema não converte "Intermediário" em B1 ou B2.
- A ordem cronológica das experiências não muda sozinha. Projeto pessoal é sinalizado e comprimido.
- Itens suspeitos no perfil-mestre são só avisados. Não há ferramenta de limpeza nesta fase.
- A auditoria é local, síncrona e sem IA. Roda a cada edição na revisão.
- Valores provisórios, a calibrar com casos reais: limite de similaridade de conquistas, limites do orçamento de tamanho (meta de 2 páginas) e limite de sobreposição de responsabilidades. São estimativas, não medições.
- Questões abertas no PRD (mapa CEFR do perfil existente, lista de itens técnicos fixa ou por IA, causa do Kubernetes ausente no caso de referência): se alguma impedir uma task, pare e pergunte.

## 6. Ao terminar

Faça o push para a branch da sessão (após checar o estado do PR) e entregue um resumo: tasks concluídas, resultados dos testes comparados com a linha de base, pendências e as questões em aberto que ainda dependem de mim.
```

## Notas para quem abre a sessão

- A sessão precisa de acesso ao repositório `adrianojtf/job-sync`.
- Nenhuma task exige chave de provedor para os testes: os adapters de IA usam clientes falsos.
