# Caso de referência 002: Engenheiro(a) de Software Sênior, 100% remoto (PJ)

Anexo ao `prd-job-0048.md`. Vaga em português. Currículo-base em inglês. O texto da vaga não é copiado aqui.

## 1. Dados objetivos do anúncio

| Item | Valor |
|---|---|
| Senioridade | Sênior (explícita) |
| Anos de experiência | Não informado |
| Modalidade | 100% remoto |
| Contrato e salário | PJ, R$ 11.000 por mês |
| Urgência | "Urgente" |
| Idioma, formação | Não informados |
| Estrutura | Lista única "O que buscamos?"; só um item vem marcado como diferencial |

## 2. Anotação de importância

Decisão final: a do autor. A coluna do assistente foi feita antes, de forma independente.

| Requisito | Assistente | Autor | Situação |
|---|---|---|---|
| React, Next.js, Node.js | Obrigatório | Obrigatório | Coincide |
| Engenharia de software em Plataforma, Infraestrutura ou Dados (grupo "ou") | Obrigatório, grupo | Grupo "ou" tratado como um requisito | Coincide |
| AWS | Obrigatório | Sem resposta | Assumido, não confirmado |
| IaC: Terraform ou CloudFormation (grupo "ou") | Obrigatório, grupo | Grupo "ou" tratado como um requisito | Coincide no grupo |
| Docker ou ECS (grupo "ou") | Esperado, grupo | Sem resposta | Assumido, não confirmado |
| CI/CD | Obrigatório | Sem resposta | **A confirmar** |
| Observabilidade | Obrigatório | **Esperado** | **Diverge: vale a do autor** |
| Monitoramento de ambientes produtivos | Obrigatório | **Esperado** | **Diverge: vale a do autor** |
| Ferramentas de desenvolvimento assistido por IA | Desejável (diferencial explícito) | Sem resposta | Assumido, não confirmado |

Sinais de alerta (assistente, sem resposta do autor): perfil muito amplo (web full-stack, plataforma, infraestrutura e dados), "Urgente", sem contexto de produto ou empresa, sem anos de experiência.

## 3. O que a divergência ensina

- Itens da mesma lista, sem separação no texto, receberam importâncias diferentes. Para o autor, observabilidade e monitoramento são práticas de operação esperadas de um perfil sênior, não tecnologias eliminatórias.
- Uma regra por posição na lista não basta. A classificação precisa olhar o tipo do requisito (tecnologia nomeada ou prática de engenharia). Esse ponto deve ser testado na calibração com a base.
- Registrar a divergência é o objetivo da anotação independente: o PRD mede a concordância pela decisão do autor.

## 4. Linha de base: nota atual do ATS

Lista de requisitos montada à mão, contra o currículo-base.

| Cenário | Nota | Faltantes apontados |
|---|---|---|
| Nomes em inglês e siglas | 18 | Next.js, Node.js, AWS, Terraform, CloudFormation, ECS, CI/CD, observability, monitoring |
| Nomes em português, como no anúncio | 17 | Os mesmos, mais "engenharia de software" |

## 5. Achados confirmados

1. **Falso negativo entre idiomas:** "engenharia de software" sai como faltante em um currículo de Software Engineer.
2. **Grupos "ou" não existem:** o modelo atual trata cada alternativa como requisito separado. Com Docker no currículo, o ECS ainda sairia como faltante.
3. **Lacunas reais:** Next.js, Node.js, AWS, Terraform, CloudFormation e ECS não aparecem no currículo.
4. **Resultado esperado após a melhoria (a validar):** Docker cobre o grupo "Docker ou ECS"; React coberto; os obrigatórios ausentes rebaixam a faixa da nota; observabilidade e monitoramento ausentes pesam menos por serem esperados.
