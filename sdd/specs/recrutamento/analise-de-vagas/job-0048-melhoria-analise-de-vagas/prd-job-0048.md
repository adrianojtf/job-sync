# Documento de Requisitos de Produto (PRD)

- **Código**: `JOB-0048`
- **Módulo**: `recrutamento`
- **Subsistema**: `analise-de-vagas`
- **Resumo da funcionalidade**: `melhoria-analise-de-vagas`
- **Status**: Rascunho

## Visão Geral

O candidato usa a análise de vaga para decidir o que mudar no currículo. Hoje a análise não reflete o mercado: todo requisito pesa igual, a comparação é por texto literal e a nota não distingue o eliminatório do diferencial.

Este PRD reestrutura as três análises (extração de requisitos, anúncio e ATS/match) em torno de requisitos com importância, nível exigido e evidência no currículo, com foco no ATS/match. Também avalia o uso do Jev (TypeSafe AI).

## Diagnóstico: pontos de falha identificados no código

Os itens vêm da leitura do código e foram confirmados nos sete casos de referência (`caso-referencia-00N-*.md`), com notas atuais entre 18 e 40. A pesquisa está em `pesquisa-job-0048.md`.

| # | Falha | Efeito para o candidato |
|---|---|---|
| F1 | `RequisitoTecnico` não tem peso. Obrigatório e desejável valem o mesmo na nota. | Faltar um diferencial pesa como faltar o eliminatório. |
| F2 | O ATS só considera requisitos do tipo `EXPLICITO`. Requisitos `IMPLICITO` e `AMBIGUO` são ignorados. | A nota ignora parte do que a vaga pede. |
| F3 | A cobertura é por substring: "Java" casa com "JavaScript", "Git" com "digital", "ORM" com "platforms". | Falsos positivos que inflam a nota. |
| F4 | Não há equivalência de sinônimos: "Postgres" e "PostgreSQL" não casam. | Falsos negativos. |
| F5 | Sem requisitos explícitos, a nota é 100. | Vaga mal extraída parece aderência perfeita. |
| F6 | O requisito não tem anos de experiência, nível de senioridade ou contexto de uso. | "5 anos" e "noções" geram o mesmo resultado. |
| F7 | O ATS mede presença da palavra, não evidência de uso. Uma tecnologia em uma lista de skills conta como uma usada por anos. | A nota ignora a profundidade. |
| F8 | A avaliação do anúncio (Jev) mede a qualidade do texto, não a vaga, e o score geral é média simples. | Ajuda pouco a adaptar o currículo. |
| F9 | Não há vagas anotadas à mão para medir acerto. | Não há como provar que uma mudança melhorou o resultado. |
| F10 | Vaga em português é comparada com currículo em inglês, e o seletor de idioma abre sempre em português. | "Engenharia de software" sai faltante em um currículo de Software Engineer. |

## Objetivos

- Representar a importância de cada requisito em quatro níveis: obrigatório, esperado, desejável e contexto. A importância é inferida do texto (seção, repetição, tom) e nunca depende só de palavras como "obrigatório".
- Calcular o ATS/match por importância, nível exigido e evidência no currículo.
- Eliminar os falsos positivos e negativos de F3, F4 e F10.
- Decidir com dados se o Jev entra nas análises, e em quais.
- Criar uma base de vagas anotadas à mão para medir a qualidade das análises.

Metas a confirmar na Tech Spec:

- Concordância de, no mínimo, 85% com a anotação manual na base.
- Zero falsos positivos por palavra contida em outra e zero falsos negativos por sinônimo ou versão no caso 001 ("JavaScript", "RESTful APIs", "Java 25").
- No caso 001, a análise deve apontar a formação (tecnólogo contra bacharelado) como obrigatório parcial e TDD como ausente.

## Histórias de Usuário

1. Como candidato, quero saber o que é obrigatório e o que é desejável na vaga, para priorizar o que ajustar.
2. Como candidato, quero que a nota pese mais os obrigatórios.
3. Como candidato, quero que "PostgreSQL" cubra "Postgres".
4. Como candidato, quero ver se falta o requisito ou só a evidência, para saber se ajusto a redação ou admito a lacuna.
5. Como candidato, quero que o currículo saia no idioma da vaga sem trocar o seletor.
6. Como candidato, quero que requisitos mal extraídos sejam sinalizados, para não confiar numa nota 100.

## Funcionalidades Principais

### 1. Peso e nível dos requisitos (análise 1)

Cada requisito extraído passa a informar importância, anos ou nível pedidos (quando houver) e o trecho do anúncio que justifica a classificação.

Requisitos funcionais:

1. O sistema deve classificar cada requisito em: obrigatório (eliminatório), esperado (stack ou prática da equipe, sem ser exigido), desejável ou contexto.
2. O sistema deve extrair anos, nível pedido e profundidade exigida (noções, básico, sólido, avançado).
3. Cada requisito aponta o trecho do anúncio de origem.
4. Quando o anúncio separa seções (por exemplo Requirements e Preferred), a seção prevalece sobre o tipo do requisito, mas "noções", "conhecimento básico" e "diferencial" rebaixam a importância; sem separação, valem o tipo do item, a repetição e o tom (um item em Responsabilidades e em Diferenciais pesa mais que o rótulo). Com baixa confiança, o sistema marca "importância incerta" e aplica um peso padrão documentado.
5. O sistema deve extrair a senioridade quando houver sinal.
6. O sistema deve ampliar as categorias: banco de dados, idioma, formação, certificação e soft skill.
7. O sistema não deve inventar requisitos.
8. O sistema deve sinalizar exigência desproporcional (por exemplo, "track record em hypergrowth com milhões de usuários" como requisito obrigatório).
9. Dados ausentes (senioridade, anos, modalidade) aparecem como "não informado".

### 2. ATS/match ponderado (análise 3)

Requisitos funcionais:

10. A nota deve seguir barreira mais ranking: requisito obrigatório ausente ou parcial rebaixa a faixa da nota; esperados e desejáveis somam dentro da faixa. Os pesos serão calibrados com a base de referência.
11. Requisitos implícitos e ambíguos são tratados à parte.
12. A comparação deve casar a tecnologia como palavra inteira, nunca como parte de outra palavra.
13. O sistema deve reconhecer sinônimos e variações de nome de uma mesma tecnologia. Quando a vaga pede uma versão ("Java 11 ou superior", "Spring Framework 5"), a tecnologia sem versão no currículo conta como cobertura parcial, não como ausente; versão igual ou maior satisfaz "ou superior"; versão exata diferente (Java 25 pedido, Java 21 no currículo) também é parcial.
14. O sistema deve classificar cada requisito como: coberto com evidência de uso, apenas citado, adjacente (por exemplo, Clean Architecture para DDD, ou MySQL e PostgreSQL para "banco relacional") ou ausente. A evidência é comparada com a profundidade exigida: "noções" é coberta por tecnologia apenas citada. Requisitos com nome usam regras determinísticas; requisitos descritivos usam busca por significado, com resultado coberto, incerto ("confirmar") ou ausente, sempre citando o trecho do currículo; sem trecho, não há cobertura. Mais evidência nunca reduz a nota. "Ensino superior" é coberto por tecnólogo; "bacharelado" fica parcial.
15. O sistema deve comparar anos e nível exigidos com o currículo, sinalizando a diferença; anos abaixo do exigido dão cobertura parcial, e os anos contam cargos de desenvolvimento, em qualquer linguagem do grupo pedido. Quando a vaga pede só um nível ("pleno", "sênior"), o sistema calcula os anos na tecnologia pelas datas do currículo e os exibe junto do nível; a equivalência entre nível e anos será calibrada com a base.
16. Sem requisitos extraídos, o sistema deve sinalizar "análise inconclusiva" em vez de nota 100.
17. O resultado deve listar os ausentes separados por importância.
18. A nota deve vir com a explicação dos fatores que a compõem.
19. A nota deve considerar skills, cargo, formação, certificações e anos de experiência (os filtros mais usados por recrutadores, segundo a Jobscan). Soft skills são requeridas, obrigatórias só se a vaga o declarar, e aparecem como alerta fora da nota; idioma é barreira só quando a vaga o declara obrigatório de forma expressa ("mandatory"). Anúncio em inglês que não cita idioma implica inglês como requisito implícito. A experiência no setor (por exemplo fintech) é uma barreira de domínio, separada das tecnologias.
20. O resultado deve indicar, por requisito, se o ajuste é de redação (citado ou adjacente) ou lacuna real, sem sugerir experiência inexistente. Na adaptação, a versão pedida só entra no currículo se o candidato confirmar que a usou.

### 3. Idioma e alternativas

Requisitos funcionais:

21. O sistema deve detectar o idioma da descrição da vaga (português ou inglês) e usá-lo como padrão do seletor de idioma do currículo (telas Ajustar para uma vaga e Descobrir vagas). O usuário pode alterar; se a detecção for inconclusiva, o padrão é português.
22. A comparação deve funcionar com os dois no mesmo idioma e reconhecer termos equivalentes entre português e inglês ("observabilidade" e "observability").
23. Alternativas ("Terraform ou CloudFormation") e listas de exemplos ("como Spring Boot, FastAPI ou NestJS", "ou similares") devem formar um grupo: um item equivalente cobre o grupo.

### 4. Avaliação do anúncio orientada à decisão (análise 2)

Requisitos funcionais:

24. Além das dimensões atuais, a análise do anúncio deve informar se estão informados: senioridade, modalidade e tipo de contrato.  Deve também avaliar sinais de alerta (exigência desproporcional, descrição genérica).
25. O score geral deve poder ponderar as dimensões, com pesos definidos e documentados.
26. A avaliação deve continuar não bloqueante.

### 5. Estudo de viabilidade do Jev

O Jev devolve decisões estruturadas (score, probabilidades, confiança), sem texto livre e sem fazer conta. Hipótese: o GPT extrai os requisitos; o Jev classifica importância (Choice) e evidência (Score); o código calcula anos e nota.

Requisitos funcionais:

27. O estudo deve avaliar o Jev para classificar a importância de um requisito, estimar a senioridade, estimar a evidência no currículo e pontuar sinais de alerta. Anos de experiência ficam fora do Jev.
28. O estudo deve comparar o Jev com o GPT na base: concordância, consistência, latência e custo.
29. O estudo registra o resultado por caso de uso.
30. O Jev é o padrão para classificar importância, evidência e idioma; o GPT só entra se o estudo reprovar.

### 6. Uso na geração do currículo adaptado

Requisitos funcionais:

31. A geração do currículo adaptado deve usar a mesma análise de vaga (importância, profundidade, grupos e versão) para priorizar o que destacar, sem afirmar além da profundidade comprovada no currículo.

### 7. Base de vagas de referência

Requisitos funcionais:

32. Deve existir uma base de vagas reais anotadas à mão (requisitos, importância, senioridade) para medir o acerto antes e depois. A meta inicial é de 10 vagas, enviadas pelo autor em sequência, cada uma anotada de forma independente pelo autor e pelo assistente, com divergências decididas pelo autor.
33. A base deve ter vagas variadas: senioridades, com e sem indicação de importância, português e inglês.
34. A base deve ser versionada no repositório, com dados pessoais removidos.

## Experiência do Usuário

- O resultado do ATS/match agrupa os requisitos por importância e por situação (coberto com evidência, citado, adjacente, ausente).
- A nota vem com a explicação; cada ausência mostra se é eliminatória.
- Análise inconclusiva aparece sem nota.
- A primeira entrega cobre API e backend, mais o idioma padrão do seletor.

## Restrições Técnicas de Alto Nível

- Manter a separação entre domínio, aplicação e adapters.
- Preservar os contratos da API ou versioná-los.
- Vagas e currículos contêm dados pessoais enviados a provedores externos de IA. Nome, e-mail, telefone e links pessoais devem ser removidos do currículo antes do envio. A base de referência não pode conter dados pessoais.
- Jev (`jev-1.14.0`): 64 mil tokens por requisição, 32 mil por pergunta; contagem, aritmética e datas ficam no código.
- O Jev só entra onde o estudo de viabilidade aprovar. O fluxo atual não pode depender dele para funcionar.

## Fora de Escopo

- Alteração da interface (frontend e Streamlit), exceto o idioma padrão do seletor.
- Outros idiomas.
- Aviso de candidato acima do nível da vaga.
- Localização, salário e benefícios.
- Bloquear candidatura pela nota.
- Reescrever o currículo automaticamente a partir da nota do ATS.
- Redesenhar a extração por link (JOB-0047) ou a descoberta (JOB-0007).

## Questões em Aberto

1. Qual é a retenção e a exclusão de dados enviados à OpenAI e à TypeSafe? A documentação do Jev não informa; consultar as políticas de privacidade.
2. Qual é a lista final de sinais de alerta? Será definida ao anotar a base.
3. As soft skills entram na nota ou ficam só como alerta? Recomendação: só alerta.

## Referências

- Pesquisa de apoio: `pesquisa-job-0048.md`
- Casos e Tech Specs: `caso-referencia-*.md`, `techspec-job-0048-[a-e]-*.md`
- PRD relacionado: `job-0013-avaliacao-vaga-experiencia-gpt-luna-jev/prd-job-0013.md`
- TypeSafe AI, documentação do Jev: https://docs.typesafe.ai/
