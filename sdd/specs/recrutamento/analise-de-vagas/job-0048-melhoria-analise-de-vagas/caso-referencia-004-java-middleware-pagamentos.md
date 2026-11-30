# Caso de referência 004: Java Middleware Engineer (pagamentos, em inglês)

Anexo ao `prd-job-0048.md`. Vaga em inglês. Currículo-base em inglês. O texto da vaga não é copiado aqui.

**Status da anotação:** independente. O assistente anotou primeiro; o autor respondeu em seguida. Decisão final: a do autor.

## 1. Dados objetivos do anúncio

| Item | Valor |
|---|---|
| Estrutura | Seções "Requirements", "Preferred Qualifications" e "Languages" |
| Anos | 5 anos de Java em middleware ou backend; 1 ano de Java 11 ou superior |
| Idiomas | Inglês avançado e espanhol, ambos "mandatory" |
| Instrução | Enviar o currículo em inglês |
| Não informados | Salário, modalidade, localização, senioridade explícita |

## 2. Anotação de importância

| Item | Assistente | Autor | Situação |
|---|---|---|---|
| Bacharelado, 5 anos de Java, 1 ano de Java 11+, Spring Boot/Cloud, Spring 5, OAuth2, JPA/ORM, REST, Git (9 itens) | Obrigatório | Obrigatório | Coincide |
| Experiência no setor financeiro (fintech, pagamentos, bancos) | Obrigatório (setor) | Barreira de domínio | Coincide, com refinamento: é categoria própria, separada das tecnologias |
| Inglês avançado e espanhol | Obrigatório, eliminatório | Eliminatório | Coincide |
| OOD, SOLID e programação funcional | Esperado | Obrigatório | **Diverge** |
| Event-driven e mensageria assíncrona | Esperado | Obrigatório | **Diverge** |
| Boas práticas (testes unitários, clean code, code review) | Esperado | Obrigatório | **Diverge** |
| Analítico e resolução de problemas | Baixo peso | Obrigatório | **Diverge** |
| Trabalho independente em time internacional | Baixo peso | Obrigatório | **Diverge** |
| Escrita técnica | Baixo peso | Obrigatório | **Diverge** |
| Preferred: AWS, CI/CD, alto volume, conceitos de pagamentos, monitoramento | Desejável | Desejável (sem contestação) | Coincide |
| Sinais de alerta | Lista longa de "strong/excellent", espanhol num cargo Java, stack possivelmente datada (hipótese) | Nenhum | **Diverge** |

**Concordância na seção "Requirements": 10 de 16 itens (62,5%).** Abaixo da meta de 85% do PRD. A amostra é de um caso.

## 3. O que a divergência ensina

- As 6 divergências vêm de **uma única regra**: quando o anúncio tem uma seção "Requirements" separada de "Preferred", o autor trata tudo dentro dela como obrigatório. O assistente rebaixou práticas e soft skills por tipo de item.
- No caso 002, a lista não tinha separação, e o autor tratou observabilidade e monitoramento como esperados. A conclusão é: **a seção declarada prevalece; o tipo do requisito só decide quando a lista não tem separação**.
- O caso 003 (seção "O que desejamos?") foi anotado pelo assistente com práticas como esperado. Pela regra acima, essas linhas deveriam ser obrigatórias. O caso 003 precisa de revisão.
- Idioma declarado como obrigatório pela vaga é eliminatório. Isso refina a decisão de manter idioma fora da nota: idioma segue como alerta, exceto quando a vaga o declara obrigatório, caso em que é barreira.
- Experiência no setor é uma categoria própria (barreira de domínio), separada de tecnologias.

## 4. Linha de base: nota atual do ATS

Lista de 27 requisitos montada à mão, sem grupos.

| Cenário | Nota | Observação |
|---|---|---|
| Todos os nomes, sem grupos | 22 | 21 faltantes, entre eles Java 11, Spring Framework 5, JPA, Bachelor's degree, FinTech, Spanish |

## 5. Achados confirmados

1. **Falso positivo de "ORM":** casa com "platforms" e "performance".
2. **Falso positivo de "SOLID":** casa com "solid engineering practices" do perfil.
3. **Falso negativo de versão:** "Java 11" e "Spring Framework 5". Regra definida: cobertura parcial; "ou superior" é satisfeito por versão igual ou maior.
4. **Adjacência ignorada:** Hibernate para JPA, RabbitMQ para mensageria.
5. **Lacunas reais no currículo:** bacharelado (tem tecnólogo), espanhol (sem seção de idiomas), experiência explícita em pagamentos, OAuth2, Spring Cloud, AWS, CI/CD.

## Revisão posterior (caso 006)

Soft skills são requeridas, mas só obrigatórias quando a vaga o declara de forma expressa. Nesta vaga, as soft skills passam para esperado. A anotação original acima foi mantida para preservar a medição de concordância.
