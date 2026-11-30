# Caso de referência 007: Backend Java sênior em plataforma de mensageria (em inglês)

Anexo ao `prd-job-0048.md`. Vaga em inglês. Currículo-base em inglês. O texto da vaga não é copiado aqui.

**Status da anotação:** independente nos itens 1, 2, 4 e 5. O item 3 foi delegado ao assistente.

## 1. Dados objetivos do anúncio

| Item | Valor |
|---|---|
| Estrutura | Responsabilidades, "Requirements" (com bullets vazios por erro de formatação) e "Big Plus" |
| Anos | "Pelo menos 8 anos" de Java/JVM em backend |
| Níveis | "Strong experience", "Strong Knowledge", "Strong understanding", "preferably" |
| Alternativas | "Kafka and/or RabbitMQ", "Docker and/or Kubernetes" |
| Não informados | Salário, modalidade, localização |

## 2. Anotação de importância

| Item | Assistente | Autor | Decisão final |
|---|---|---|---|
| 8 anos de Java/JVM | Obrigatório, 8 anos | Anos abaixo do exigido: cobertura parcial | Obrigatório; abaixo de 8 anos é parcial |
| "Preferably MySQL" e "preferably AWS" | Rebaixam só a opção preferida; SQL e cloud seguem obrigatórios | Sim | Coincide |
| "Strong experience", "Strong Knowledge", "Strong understanding" | Não rebaixam | Delegou ("o que sugere?") | Não rebaixam; elevam a profundidade exigida para "sólido" |
| Inglês avançado ou fluente, em "Requirements" | Obrigatório, barreira | Obrigatório | **Diverge:** é obrigatório, sem barreira |
| Sinais de alerta (nível inconsistente, formatação quebrada) | Dois sinais | Nenhum | **Diverge** |

## 3. O que as decisões ensinam

- **Barreira só com declaração expressa.** Idioma é eliminatório quando a vaga diz "mandatory" (caso 004). Em "Requirements" sem essa palavra (caso 007), é só obrigatório.
- **Anos abaixo do exigido dão cobertura parcial**, não ausência.
- **"Preferably" rebaixa só a opção preferida**, não o requisito geral.
- **Termo "strong" não rebaixa a importância**; eleva a profundidade exigida para "sólido".
- **Inconsistência de nível no texto e formatação quebrada não são sinais de alerta.**
- **Falta definir como contar os anos:** só cargos de desenvolvimento (cerca de 5 anos e 3 meses no currículo-base), ou também as ferramentas internas em Java no suporte (cerca de 7 anos e 4 meses no total). Sem decisão do autor, vale a leitura mais conservadora: só desenvolvimento; as ferramentas de suporte entram como evidência de uso, sem somar anos.

## 4. Linha de base: nota atual do ATS

| Cenário | Nota | Faltantes apontados |
|---|---|---|
| Todos os nomes, sem grupos | 27 | JVM, Spring Framework, NoSQL, Redis, Kafka, distributed applications, AWS, Kubernetes, logging, monitoring, observability, Bachelor's degree, Advanced English, Kotlin, Reactor, gRPC, Protobuf, event-driven architectures, high-scale distributed systems |

## 5. Achados confirmados

1. **Hierarquia ignorada:** "Spring Framework" sai faltante com Spring Boot no currículo; "JVM" sai faltante com anos de Java.
2. **Variação de forma:** "distributed applications" não casa com "distributed systems"; "monitoring" não casa com "monitored".
3. **Alternativas contadas uma a uma:** Kafka e Kubernetes saem faltantes, mesmo com RabbitMQ e Docker no currículo.
4. **Anos abaixo do exigido:** o currículo-base tem menos que os 8 anos pedidos, o primeiro caso em que isso ocorre.
5. **Formatação quebrada:** o texto traz bullets vazios, e a extração precisa ignorá-los.
