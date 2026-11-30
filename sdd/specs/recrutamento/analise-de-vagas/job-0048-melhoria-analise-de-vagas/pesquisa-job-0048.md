# Pesquisa de apoio: peso de requisitos e uso do Jev (JOB-0048)

Anexo ao `prd-job-0048.md`. Data da pesquisa: 2026-11-30. Todas as fontes são secundárias ou de marketing, salvo indicação. Nenhuma fórmula oficial de pontuação foi encontrada.

## 1. Como o mercado trata requisitos

O padrão é barreira mais ranking: o requisito obrigatório elimina; o desejável só ordena.

| Plataforma | Tratamento | Fonte |
|---|---|---|
| LinkedIn "How You Match" | Compara o perfil com requisitos obrigatórios e desejáveis, extraídos da descrição (formação, skills, anos de experiência, cargo atual). Mostra "x de y skills". | https://www.linkedin.com/help/linkedin/answer/a7120158 ; https://blog.linkedin.com/2018/may/14/introducing-how-you-match-on-linkedin-jobs ; https://www.linkedin.com/help/linkedin/answer/a793433 |
| LinkedIn (recrutador) | Rejeição automática só com pergunta marcada como obrigatória (must-have). Fonte indireta, de fornecedor. | https://www.joveo.com/blog/knockout-questions-screening-applicants/ |
| Gupy (Gaia) | Obrigatório não cumprido pode reprovar; desejável entra na ordenação. A empresa ajusta critérios e pesos. | https://www.gupy.io/inteligencia-artificial/ordenacao-de-pessoas-candidatas-em-vagas ; https://www.gupy.io/blog-do-emprego/o-que-a-gaia-avalia |

## 2. Pesos numéricos: não há referência oficial

- Blogs de fornecedores citam "falta de obrigatório tira 20 a 30 pontos". Não é verificável. Fonte: https://resumegyani.com/ats-guides/how-ats-scores-resumes
- Projetos abertos usam, por exemplo, 75% obrigatórios e 25% desejáveis na nota de skills (https://github.com/f451h/resume-job-matcher), ou 45% obrigatórios, 15% experiência e 10% desejáveis. Sem validação empírica.
- Padrões recorrentes nesses projetos: lacuna de anos é penalidade pequena; skill recente pesa mais que antiga.

Conclusão: o peso será nosso e precisa de calibração com a base de vagas anotadas.

## 3. Extração de importância é lacuna conhecida

- SkillSpan: 391 vagas, 12,5 mil trechos anotados; cobre hard e soft skills, não importância. https://arxiv.org/abs/2204.12811
- Revisão de mercado de trabalho nota que exigido versus preferido costuma ser ignorado. https://arxiv.org/pdf/2510.01470
- Não foi encontrado benchmark pronto. A base de referência do PRD precisa ser construída.

## 4. Sinais de importância no texto (indício, vindo de blogs)

- Obrigatório: required, must have, mínimo, exigido.
- Desejável: preferred, a plus, nice to have, desejável.
- Diferencial: diferencial, ideal candidate.

As fontes indicam que os termos não têm significado uniforme.

## 5. Jev (fontes secundárias; confirmar em docs.typesafe.ai)

- Três tipos de pergunta: Choice, Score e Noul. Não gera texto. https://developers.cloudflare.com/ai/models/typesafe/jev/
- Choice escolhe uma opção de conjunto fixo; Score devolve nível, distribuição e confiança.
- Limite relatado de cerca de 32 mil tokens para estado mais a maior pergunta. A acurácia cai com contexto irrelevante. https://mastra.ai/research/decision-models-context-rot
- Relato de que não conta nem faz conta de datas. https://www.datacamp.com/tutorial/jev-api-tutorial

## 6. Divisão de responsabilidades proposta

| Etapa | Quem faz |
|---|---|
| Extrair requisitos e trecho de origem | GPT |
| Classificar importância (obrigatório, desejável, diferencial) | Jev (Choice), a validar |
| Classificar evidência no currículo (nenhuma, citada, usada, aprofundada) | Jev (Score), a validar |
| Calcular anos de experiência e comparar | Código |
| Combinar na nota (barreira mais ranking) | Código |

Regra de nota sugerida, a calibrar: obrigatório ausente rebaixa a faixa da nota; desejável e diferencial somam dentro da faixa; importância não informada usa peso padrão com aviso.

## 7. Riscos e lacunas

- Anúncios do LinkedIn muitas vezes não separam obrigatório de desejável. O resultado deve expor "importância incerta" quando a confiança for baixa.
- O peso medido pela IA é estimativa; sem a base anotada não há como medir o erro.
- Não há dados específicos de recrutadores brasileiros além do material de marketing da Gupy.
- Os limites do Jev vêm de terceiros e podem ter mudado.
