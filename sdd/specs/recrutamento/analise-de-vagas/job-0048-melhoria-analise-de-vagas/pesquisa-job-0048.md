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

## 5. Jev (documentação oficial, lida em 2026-11-30)

Fonte: https://docs.typesafe.ai/ (páginas Models, Score, Choice, Model jaggedness, Request rules and errors).

- Tipos de pergunta: Choice, Score, Noul e Box. Sem geração de texto. Cada pergunta é avaliada em paralelo e isolada.
- Contexto de `jev-1.14.0`: 64 mil tokens por requisição e 32 mil por pergunta (estado mais uma pergunta). Não há limite de quantidade de perguntas. O modo de contexto longo (262 mil) é mais lento e menos preciso.
- Choice: até 255 opções. Score: de 2 a 10 níveis, uma dimensão por pergunta. Corpo da requisição: até 32 MiB.
- Preço: US$ 0,042 por milhão de tokens de entrada; saída gratuita.
- Falhas conhecidas: não conta de forma confiável, não faz aritmética, não compara datas, lê de forma literal, perde precisão com estado grande e irrelevante, e a ordem das opções de Choice pode mudar a resposta (recomendação: reordenar e checar a consistência).
- A documentação recomenda decompor em perguntas atômicas e combinar o resultado em código.
- Retenção e uso de dados enviados: não consta nas páginas lidas. Consultar a política de privacidade da TypeSafe fora da documentação técnica.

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
- A política de retenção de dados do Jev não foi encontrada.

## 8. Evidência por significado (pesquisa de 2026-11-30)

Pergunta: para requisitos descritivos sem nome de tecnologia ("in-depth experience in server-side, multi-threaded and asynchronous development"), o sistema deve procurar evidência no currículo por significado, e não pela palavra?

Achados (resumos de busca; não li os artigos completos):

- **Palavra-chave perde equivalentes.** Um artigo de 2026 descreve a triagem clássica como um limiar de sobreposição rígido, que privilegia precisão e perde termos equivalentes que não estejam codificados. https://arxiv.org/pdf/2602.04087
- **Requisitos implícitos são um problema conhecido.** Estudos de vagas observam que as habilidades costumam ser escritas sem o nome exato, e que a busca por palavra-chave e o reconhecimento de entidades falham nesses casos. https://arxiv.org/pdf/2601.03558
- **Embeddings aumentam a cobertura, mas têm precisão fraca.** Um trabalho de 2026 descreve "poor precision in embeddings" e propõe reordenação. https://arxiv.org/pdf/2604.02539
- **Combinação é o padrão.** Fontes de blog dizem que os sistemas combinam checagem por palavra para requisitos rígidos com pontuação semântica. Sem estudo independente com taxas de falso positivo. https://resumematcher.fyi/blog/how-resume-matching-algorithms-actually-work
- **Risco de inventar habilidade.** Um estudo observacional com 736 currículos relatou que o GPT-4 Turbo, em casos pontuais, assumiu habilidades só pelo cargo, sem evidência no texto. https://lacuna.tiptreesystems.com/work/human-and-llm-based-resume-matching-an-observational-study/wrk_5218ff2ea6fd766edac49c74431a6308
- **Alucinação favorável ao candidato.** Uma auditoria de 2025 aponta o risco de o modelo, infiel aos requisitos da vaga, gerar uma avaliação favorável de candidato não qualificado. https://arxiv.org/pdf/2507.11548
- **Teste metamórfico.** Um artigo de 2026 propõe testar que um currículo com uma habilidade relevante a mais nunca pode pontuar abaixo do original. https://arxiv.org/html/2602.18550v1

Os números de acurácia de blogs (por exemplo 89% de F1 ou ganhos de 29 a 36%) não têm fonte verificável e não foram usados.

## 9. Como o Jev se encaixa (documentação oficial)

- A documentação traz o padrão "Composite scoring": dividir o julgamento em notas atômicas e combiná-las com pesos definidos em código. O exemplo é a triagem de currículos para vagas de engenharia. https://docs.typesafe.ai/patterns/composite-scoring.md
- Uma pergunta Noul devolve um número de 0 a 1 que é a resposta e a certeza ao mesmo tempo; a decisão por limiar fica no código. Valores perto de 0,5 indicam resposta incerta. https://docs.typesafe.ai/primitives/noul.md
- O padrão "Screen with a Noul first" recomenda uma pergunta simples antes de um passo caro, com três saídas: sim claro, não claro e caso incerto tratado à parte. https://docs.typesafe.ai/patterns/noul-screen.md

## 10. Recomendação (a decidir pelo autor)

Híbrido:

1. **Regras determinísticas** para o que tem nome: palavra inteira, sinônimos, versão, hierarquia, grupos "ou". São auditáveis e baratas.
2. **Busca por significado só para requisitos descritivos** sem nome de tecnologia, com uma pergunta por requisito sobre o trecho relevante do currículo (Noul do Jev, ou o GPT). Faixas: sim claro vira "coberto com evidência"; resposta incerta vira "possível, confirmar"; não claro vira ausente.
3. **Limiares calibrados com a base**, e teste metamórfico: acrescentar uma evidência relevante nunca pode reduzir a nota.
4. **Nunca criar evidência:** o resultado cita o trecho do currículo que sustenta a resposta; sem trecho, o requisito não conta como coberto.

Riscos: o Jev lê de forma literal, então a pergunta precisa de critérios escritos com cuidado; modelos podem presumir habilidade pelo cargo; a precisão depende da calibração. Opções descartadas: só regras determinísticas (perde os requisitos descritivos) e só busca semântica (menos auditável, mais falsos positivos).
