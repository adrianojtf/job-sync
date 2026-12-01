# Regras do Projeto job-sync

## Princípios e Práticas de Design
- Clean Code
- Don't Repeat Yourself (DRY)
- KISS / YAGNI
- Tell Don't Ask
- SOLID
- Domain-Driven Design (DDD)
- Hexagonal Architecture / Ports and Adapters
- Design Patterns (GoF e outros)

## Práticas Recomendadas de Desenvolvimento
- Test-Driven Development (TDD) / Red-Green-Refactor
- Refatoração contínua

## Processamento de Código
- Seja cauteloso, fazendo apenas as mudanças que são solicitadas ou que você tem certeza de que são bem compreendidas e relacionadas à alteração solicitada.
- Quando for reutilizar uma classe ou interface já existente, verifique qual é o seu pacote para fazer o import correto.
- Considere o projeto raiz no path quando for buscar por diretórios e arquivos, para evitar criar diretórios que já existem ou no local errado.

## Ferramentas e Recursos
- Utilize o MCP (Model Context Protocol) Server da JetBrains sempre que estiver disponível.
- Para criação de PRDs, tasks, tech specs e execução de tarefas, use as skills do Devin: `/criar-prd`, `/criar-tasks`, `/criar-techspec`, `/executar-task`.

## Pull Requests
- **Antes de enviar qualquer coisa para um PR, verifique o estado dele.** Isso vale para push na branch, para editar título ou descrição e para comentar. Verifique de novo antes de cada envio, não só no começo da sessão: o PR pode ser mergeado entre uma tarefa e outra.
  - PR já conhecido: `gh api repos/{owner}/{repo}/pulls/{numero} --jq '{state, merged}'`.
  - PR da branch atual: `gh api "repos/{owner}/{repo}/pulls?head={owner}:{branch}&state=all" --jq '.[] | {number, state, merged_at}'`.
- **Se o PR estiver fechado ou mergeado, não o altere** (nem commits, nem título, nem descrição). Atualize a branch com a `main` por merge, sem push forçado, e **crie um PR novo** só com o que ainda não está na `main`.
- Cada PR descreve apenas o que ele contém. Não reaproveite a descrição de um PR já mergeado.
- Cada PR novo nasce como rascunho, salvo pedido contrário.

## Autores de Referência
- Martin Fowler
- Uncle Bob (Robert C. Martin)
- Eric Evans
- Vaughn Vernon
- Michael C. Feathers
- Harry Percival & Bob Gregory (Cosmic Python)
