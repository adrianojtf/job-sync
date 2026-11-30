# Caso de referência 003: Desenvolvedor de agentes de IA (software odontológico)

Anexo ao `prd-job-0048.md`. Vaga em português. Currículo-base em inglês. O texto da vaga não é copiado aqui.

**Status da anotação:** feita pelo assistente e aceita pelo autor, que delegou as decisões. Não houve anotação independente do autor, então este caso não entra no cálculo de concordância.

**Revisão (após o caso 004):** pela regra "a seção declarada prevalece sobre o tipo do requisito", os itens da seção "O que desejamos?" que estavam como esperado passaram para obrigatório, com aprovação do autor. Os itens de "Diferenciais" não mudam.

## 1. Dados objetivos do anúncio

| Item | Valor |
|---|---|
| Estrutura | Seções separadas: Responsabilidades, "O que desejamos?" e "Diferenciais" |
| Senioridade, anos, salário, modalidade, localização, contrato | Não informados |
| Ruído | Parágrafo promocional com emojis, número de clínicas, grupo Henry Schein |

## 2. Anotação de importância

| Requisito | Importância | Observação |
|---|---|---|
| Back-end em Java, Python ou TypeScript | Obrigatório | Grupo "ou"; a vaga pede disposição para Java |
| APIs REST, com versionamento | Obrigatório | |
| Framework de back-end (Spring Boot, FastAPI ou NestJS) | Obrigatório | Grupo "ou" aberto: lista de exemplos |
| Banco relacional (PostgreSQL, Oracle ou MySQL) e ORM (JPA/Hibernate) | Obrigatório | Grupo "ou"; a linha mistura dois requisitos |
| Testes unitários | Obrigatório | |
| Git | Obrigatório | |
| Clean Code e Design Patterns | Obrigatório | Revisado: estava como esperado; a seção "O que desejamos?" prevalece sobre o tipo do item |
| Ferramentas de IA no desenvolvimento (Claude Code, Codex ou similares) | Obrigatório | Revisado: estava como esperado. Grupo "ou" aberto ("ou similares") |
| Contato prático com LLMs (chamada de API, tool calling) | Obrigatório, barra baixa | "Mesmo em projetos pessoais" muda o nível exigido, não a importância |
| Framework de agentes (Spring AI, LangChain, OpenAI Agents SDK ou similares) | Obrigatório, barra baixa | Pede "conhecimento"; grupo "ou" aberto |
| MCP e avaliação da qualidade das respostas | Esperado | Aparecem em Responsabilidades e em Diferenciais; a repetição pesa mais que o rótulo |
| Produção com agentes, engenharia de contexto e RAG, observabilidade de agentes | Desejável | Diferenciais explícitos |
| NoSQL (Redis, MongoDB) e containers (Docker, Compose, Kubernetes) | Desejável | Diferenciais explícitos |
| Comunicação e times multidisciplinares | Obrigatório | Revisado: estava como baixo peso. Soft skill dentro da seção de requisitos; fora da nota, como alerta |
| Parágrafo da empresa | Contexto | |

Sinais de alerta (leves): texto promocional com emojis, "ambiente dinâmico e entregas rápidas", escopo amplo de responsabilidades.

## 3. Linha de base: nota atual do ATS

Medida com `CalcularAtsScore` real. A lista tem os 28 nomes citados, sem grupos, montada à mão.

| Cenário | Nota | Faltantes apontados |
|---|---|---|
| Todos os nomes, sem grupos | 32 | APIs REST, FastAPI, NestJS, Oracle, JPA, testes unitários, Clean Code, Design Patterns, Claude Code, Codex, LLM, Spring AI, LangChain, MCP, RAG, Redis, MongoDB, Docker Compose, Kubernetes |

## 4. Achados confirmados

1. **Falso positivo de "Git":** num currículo sem a skill Git, o requisito é dado como coberto, porque "digital" contém "git". No currículo-base a palavra "digital" aparece na descrição do cargo na Dígitro.
2. **Grupos de alternativas:** FastAPI, NestJS e Oracle saem como faltantes mesmo com Spring Boot, PostgreSQL e MySQL no currículo.
3. **Falso negativo de "APIs REST" contra "RESTful APIs"**, igual ao caso 001.
4. **Listas de exemplos** ("como", "ou similares") exigem um grupo aberto: um item equivalente cobre o grupo.
5. **O texto se contradiz:** MCP e avaliação de respostas estão em Responsabilidades e em Diferenciais. A importância deve considerar a repetição, não só o rótulo.

## 5. Evidência no currículo-base

- **Ajuste de redação possível:** o currículo não cita IA nem LLM. O projeto `job-sync`, do autor, usa GPT e Jev e serve de evidência, se for apresentado como projeto pessoal.
- **Adjacente:** Clean Architecture e Hexagonal Architecture, para Clean Code.
- **Lacunas reais:** testes unitários e Design Patterns (sem menção), Redis, MongoDB, Kubernetes e Docker Compose.

## Revisão posterior (caso 006)

Soft skills são requeridas, mas só obrigatórias quando a vaga o declara de forma expressa. Nesta vaga, as soft skills passam para esperado. A anotação original acima foi mantida para preservar a medição de concordância.
