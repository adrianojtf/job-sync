# Caso de referência 001: Backend Engineer (ARQ) x currículo-base

Anexo ao `prd-job-0048.md`. Anotação feita pelo assistente, **a validar pelo autor**. O currículo é resumido sem dados pessoais.

## 1. Vaga: requisitos anotados

A vaga não usa as palavras "obrigatório" ou "desejável". A importância vem da seção, da repetição e do tom.

| Requisito | Seção | Importância anotada |
|---|---|---|
| Java (fluência) | Need e stack | Obrigatório |
| Formação superior (Computação, Matemática, Física, Engenharias) | Need | Obrigatório, flexível na área |
| Inglês fluente (falado e escrito) | Need | Obrigatório |
| Track record em produto complexo, milhões de usuários, hypergrowth | Need | Obrigatório no texto, barra desproporcional (sinal de alerta) |
| Spring Boot, Postgres | Doing | Esperado |
| REST APIs, microservices | Doing | Esperado |
| TDD, DDD, CI/CD | Doing | Esperado (prática) |
| Domínio financeiro (cartões, tesouraria, cripto) | Doing | Diferencial implícito |
| Quick learner, ambicioso | Need | Baixo peso (soft skill) |
| Senioridade, anos, salário, modalidade, localização | Ausentes | Não informado |

## 2. Currículo: evidência por requisito

| Requisito | Situação | Evidência |
|---|---|---|
| Java | Usado, aprofundado | Backend com Java e Spring Boot desde dez/2020, com métricas |
| Spring Boot | Usado, aprofundado | Bullets de desempenho e volume (5 milhões de tickets por mês) |
| Postgres | Citado, uso parcial | Em skills e no perfil; "conhecimento básico" no cargo mais antigo |
| REST APIs | Citado como "RESTful APIs" | Skills e perfil |
| Microservices | Citado | Skills e perfil |
| TDD | Ausente | Sem menção |
| DDD | Ausente, adjacente | Tem Clean Architecture e Hexagonal Architecture |
| CI/CD | Ausente, adjacente | Tem Docker, Maven e Sonar, sem citar pipeline |
| Inglês fluente | Sem declaração | O currículo está em inglês, mas não declara nível |
| Formação superior | Parcial, abaixo do pedido | Tecnólogo (Associate Degree), a vaga pede bacharelado ou superior |
| Track record hypergrowth | Parcial | 500 mil usuários diários e 5 milhões de tickets por mês, em telecom |
| Domínio financeiro | Parcial | Módulo de contas a receber de ERP; sem cartões, tesouraria ou cripto |

## 3. Linha de base: nota atual do ATS

Medida com `CalcularAtsScore` real. A lista de requisitos foi montada à mão (a extração por GPT não foi executada). O script está fora do repositório, no scratchpad da sessão.

| Cenário | Nota | Faltantes apontados |
|---|---|---|
| A: 10 requisitos como no anúncio | 40 | REST APIs, TDD, DDD, CI/CD, English fluency, Bachelor's degree |
| B: com "Java 25" no lugar de "Java" | 38 | Java 25, REST APIs, TDD, DDD, CI/CD |
| C: currículo só com JavaScript, requisito "Java" | 100 | nenhum (falso positivo) |
| D: nenhum requisito extraído | 100 | nenhum |

## 4. Achados confirmados pela medição

1. **Falso negativo de sinônimo:** "REST APIs" não casa com "RESTful APIs", que está no currículo.
2. **Falso negativo de versão:** "Java 25" faz o Java, que é o requisito mais forte da vaga, sair como faltante.
3. **Falso positivo:** "Java" casa com "JavaScript" (cenário C).
4. **Nota 100 sem base** quando não há requisitos (cenário D).
5. **Sem peso:** TDD, DDD e CI/CD (esperados) pesam o mesmo que Java; a lacuna real de formação (bacharelado) aparece igual a qualquer outra.
6. **Informação perdida:** "English fluency" aparece como faltante, mas o currículo em inglês é indício parcial; "DDD" e "CI/CD" têm adjacentes (Clean/Hexagonal, Docker/Maven/Sonar) que o cálculo não vê.

## 5. Resultado esperado após a melhoria (a validar)

Java, Spring Boot e Postgres cobertos; REST e microservices cobertos por sinônimo; TDD ausente; DDD e CI/CD adjacentes; formação e inglês sinalizados como obrigatórios sem evidência plena; "track record" marcado como barra alta. A faixa da nota deve refletir o obrigatório parcial (formação), não só a contagem de palavras.
