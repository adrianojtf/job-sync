# Documento de Requisitos de Produto (PRD)

- **Código**: `JOB-0048`
- **Módulo**: `recrutamento`
- **Subsistema**: `analise-de-vagas`
- **Resumo da funcionalidade**: `melhoria-analise-de-vagas`
- **Status**: Rascunho

## Visão Geral

O candidato usa a análise de vaga para decidir se vale a pena se candidatar e o que mudar no currículo. Hoje essa análise não reflete como o mercado avalia: todo requisito pesa igual, a comparação é por texto literal e a nota não distingue o eliminatório do diferencial.

Este PRD reestrutura as três análises (extração de requisitos, avaliação do anúncio e ATS/match) em torno de requisitos com importância, nível exigido e evidência no currículo. O foco principal é a análise 3 (ATS/match). O PRD também avalia o uso do Jev (TypeSafe AI).

## Diagnóstico: pontos de falha identificados no código

Os itens vêm da leitura do código. F1 a F5 e F7 foram confirmados no caso 001 (`caso-referencia-001-arq-backend-engineer.md`): nota 40, com falso negativo para "REST APIs" contra "RESTful APIs" e para "Java 25", e falso positivo de "Java" em "JavaScript". A pesquisa está em `pesquisa-job-0048.md`.

| # | Falha | Efeito para o candidato |
|---|---|---|
| F1 | `RequisitoTecnico` não tem peso. Obrigatório e desejável valem o mesmo na nota. | Currículo sem um diferencial perde tanto quanto currículo sem o requisito eliminatório. |
| F2 | O ATS só considera requisitos do tipo `EXPLICITO`. Requisitos `IMPLICITO` e `AMBIGUO` são ignorados. | A nota ignora parte do que a vaga pede. |
| F3 | A cobertura é por substring (`nome in conteudo`). "Java" casa com "JavaScript"; nomes curtos como "Go", "R" e "C" casam dentro de outras palavras. | Falsos positivos que inflam a nota. |
| F4 | Não há equivalência de sinônimos. "Postgres" e "PostgreSQL", "K8s" e "Kubernetes" não casam. | Falsos negativos que reduzem a nota sem motivo. |
| F5 | Sem requisitos explícitos, a nota é 100. | Vaga mal extraída parece aderência perfeita. |
| F6 | O requisito não tem anos de experiência, nível de senioridade ou contexto de uso. | "5 anos de Python" e "noções de Python" geram o mesmo resultado. |
| F7 | O ATS mede presença da palavra, não evidência de uso. Uma tecnologia em uma lista de skills conta como uma usada por anos. | A nota não mostra a profundidade da experiência. |
| F8 | A avaliação do anúncio (Jev) mede a qualidade do texto (completude, clareza, relevância, inclusão), não a vaga. O score geral é média simples. | O resultado ajuda pouco a decidir se candidatar. |
| F9 | Não há vagas anotadas à mão para medir acerto. | Não há como provar que uma mudança melhorou o resultado. |
| F10 | Vaga em português é comparada com currículo em inglês, e o seletor de idioma abre sempre em português. | "Engenharia de software" sai como faltante em um currículo de Software Engineer. |

## Objetivos

- Representar a importância de cada requisito em quatro níveis: obrigatório, esperado, desejável e contexto. A importância é inferida do texto (seção, repetição, tom) e nunca depende só de palavras como "obrigatório".
- Calcular o ATS/match ponderando por peso, por nível exigido e por evidência no currículo.
- Eliminar os falsos positivos e negativos de F3, F4 e F10.
- Decidir com dados se o Jev entra nas análises, e em quais.
- Criar uma base de vagas de referência anotadas à mão para medir a qualidade das análises.

Metas a confirmar na Tech Spec:

- Concordância de, no mínimo, 85% com a anotação manual de importância na base.
- Zero falsos positivos por palavra contida em outra e zero falsos negativos por sinônimo ou versão no caso 001 ("JavaScript", "RESTful APIs", "Java 25").
- No caso 001, a análise deve apontar a formação (tecnólogo contra bacharelado) como obrigatório parcial e TDD como ausente.

## Histórias de Usuário

1. Como candidato, quero saber o que é obrigatório e o que é desejável na vaga, para priorizar o que ajustar.
2. Como candidato, quero que a nota pese mais os requisitos obrigatórios, para refletir minha chance real de passar na triagem.
3. Como candidato, quero que "PostgreSQL" no meu currículo cubra "Postgres" na vaga, para não receber alertas falsos.
4. Como candidato, quero ver se faltou o requisito ou se ele aparece sem evidência de uso, para saber se preciso ajustar a redação ou admitir uma lacuna.
5. Como candidato, quero que o currículo saia no idioma da vaga sem eu precisar trocar o seletor, para não gerar um currículo em português para uma vaga em inglês.
6. Como candidato, quero que uma vaga com requisitos mal extraídos seja sinalizada, para não confiar em uma nota 100 sem base.

## Funcionalidades Principais

### 1. Peso e nível dos requisitos (análise 1)

Cada requisito extraído passa a informar importância, anos ou nível pedidos (quando houver) e o trecho do anúncio que justifica a classificação.

Requisitos funcionais:

1. O sistema deve classificar cada requisito em um destes níveis: obrigatório (eliminatório), esperado (parte da stack ou da prática da equipe, sem ser exigido), desejável ou contexto.
2. O sistema deve extrair anos de experiência e nível pedidos, quando o anúncio os citar.
3. O sistema deve associar cada requisito ao trecho do anúncio que o originou, para auditoria.
4. A importância deve considerar a seção do anúncio, a repetição e o tom, e não só palavras explícitas. Quando houver baixa confiança, o sistema deve marcar "importância incerta" e aplicar um peso padrão documentado.
5. O sistema deve extrair a senioridade da vaga (por exemplo júnior, pleno, sênior) quando houver sinal no texto.
6. O sistema deve ampliar as categorias para incluir, no mínimo, banco de dados, idioma, formação, certificação e soft skill.
7. O sistema não deve inventar requisitos que não estejam no texto.
8. O sistema deve sinalizar exigência desproporcional (por exemplo, "track record em hypergrowth com milhões de usuários" como requisito obrigatório).
9. Dados ausentes (senioridade, anos, salário, modalidade) devem aparecer como "não informado".

### 2. ATS/match ponderado (análise 3)

Requisitos funcionais:

10. A nota deve seguir barreira mais ranking: requisito obrigatório ausente ou parcial rebaixa a faixa da nota; esperados e desejáveis somam dentro da faixa. Os pesos serão calibrados com a base de referência.
11. Requisitos implícitos e ambíguos devem ser tratados à parte dos explícitos, com regra documentada.
12. A comparação deve casar a tecnologia como palavra inteira, nunca como parte de outra palavra.
13. O sistema deve reconhecer sinônimos e variações de nome de uma mesma tecnologia.
14. O sistema deve classificar cada requisito como: coberto com evidência de uso, apenas citado, adjacente (por exemplo, Clean Architecture para DDD) ou ausente.
15. O sistema deve comparar anos e nível exigidos com o que o currículo demonstra, sinalizando a diferença.
16. Quando a extração não encontrar requisitos, o sistema deve sinalizar "análise inconclusiva" em vez de nota 100.
17. O resultado deve listar separadamente os obrigatórios ausentes, os desejáveis ausentes e os diferenciais ausentes.
18. A nota deve vir com a explicação dos fatores que a compõem.
19. A nota deve considerar skills, cargo, formação, certificações e anos de experiência (os filtros mais usados por recrutadores, segundo a Jobscan). Idioma e soft skills devem aparecer como alertas separados, fora da nota.
20. O resultado deve indicar, por requisito, se o ajuste é de redação (citado ou adjacente) ou lacuna real, sem sugerir experiência que o candidato não tem. O uso principal é orientar a adaptação do currículo.

### 3. Idioma e alternativas

Requisitos funcionais:

21. O sistema deve detectar o idioma da descrição da vaga (português ou inglês) e usá-lo como padrão do seletor de idioma do currículo (telas Ajustar para uma vaga e Descobrir vagas). O usuário pode alterar; se a detecção for inconclusiva, o padrão é português.
22. A comparação entre vaga e currículo deve funcionar com os dois no mesmo idioma e reconhecer termos equivalentes entre português e inglês (por exemplo "observabilidade" e "observability").
23. Alternativas na vaga ("Terraform ou CloudFormation", "Docker ou ECS") devem formar um grupo: um item cobre o grupo.

### 4. Avaliação do anúncio orientada à decisão (análise 2)

Requisitos funcionais:

24. Além das dimensões atuais, a análise do anúncio deve informar se estão informados ou não: senioridade, modalidade de trabalho, tipo de contrato, remuneração e benefícios. Deve também avaliar sinais de alerta (exigência desproporcional, descrição genérica).
25. O score geral deve poder ponderar as dimensões, com pesos definidos e documentados.
26. A avaliação deve continuar não bloqueante.

### 5. Estudo de viabilidade do Jev

O Jev devolve decisões estruturadas (score ordinal, probabilidades e confiança), sem texto livre, e não faz conta. Hipótese: o GPT extrai os requisitos; o Jev classifica importância (Choice) e evidência (Score); o código calcula anos e nota.

Requisitos funcionais:

27. O estudo deve avaliar o Jev para: classificar a importância de um requisito, estimar a senioridade da vaga, estimar o nível de evidência de um requisito no currículo e pontuar sinais de alerta. Anos de experiência ficam fora do Jev.
28. O estudo deve comparar o Jev com o GPT na base de referência: concordância com a anotação manual, consistência entre execuções, latência e custo.
29. O estudo deve registrar o resultado (viável, com ressalvas ou inviável) por caso de uso, com números.
30. O Jev só deve ser adotado onde o estudo mostrar ganho mensurável.

### 6. Base de vagas de referência

Requisitos funcionais:

31. Deve existir uma base de vagas reais anotadas à mão (requisitos, importância, senioridade) para medir acerto antes e depois das mudanças. A meta inicial é de 10 vagas, enviadas pelo autor em sequência, cada uma anotada de forma independente pelo autor e pelo assistente, com divergências decididas pelo autor.
32. A base deve ter vagas variadas: diferentes senioridades, com e sem indicação de importância, em português e em inglês. O caso 001 é a primeira entrada.
33. A base deve ser versionada no repositório, com dados pessoais removidos.

## Experiência do Usuário

- O resultado do ATS/match agrupa os requisitos por importância e por situação (coberto com evidência, citado, adjacente, ausente).
- A nota geral vem acompanhada da explicação. Cada ausência mostra se é eliminatória.
- Análise inconclusiva aparece com mensagem clara, sem nota.
- O score é informativo, não garantia de aprovação.
- A primeira entrega cobre API e backend, mais o idioma padrão do seletor.

## Restrições Técnicas de Alto Nível

- Manter a separação entre domínio, aplicação e adapters.
- Preservar os contratos atuais da API, ou versionar a mudança.
- Vagas e currículos contêm dados pessoais enviados a provedores externos de IA. Nome, e-mail, telefone e links pessoais devem ser removidos do currículo antes do envio. A base de referência não pode conter dados pessoais.
- Limites do Jev (documentação oficial, `jev-1.14.0`): 64 mil tokens por requisição e 32 mil por pergunta; contagem, aritmética e comparação de datas ficam no código; enviar só o trecho relevante do currículo por pergunta.
- O Jev só entra onde o estudo de viabilidade aprovar. O fluxo atual não pode depender dele para funcionar.

## Fora de Escopo

- Alteração da interface (frontend e Streamlit), exceto o idioma padrão do seletor.
- Idiomas além de português e inglês.
- Dados externos de mercado, como salário médio.
- Bloquear candidatura ou adaptação pela nota.
- Verificar o currículo em fontes externas ou reescrevê-lo automaticamente.
- Redesenhar a extração por link (JOB-0047) ou a descoberta de vagas (JOB-0007).

## Premissas adotadas

- Código `JOB-0048` e subsistema `analise-de-vagas`.
- Decisões do autor: quatro níveis de importância, nota com cinco critérios, uso principal na adaptação do currículo, análise do anúncio ampliada, remoção de dados pessoais antes do envio, idioma do currículo seguindo o da vaga.
- Jev avaliado por viabilidade, sem compromisso de adoção.

## Questões em Aberto

1. Quais são os requisitos de retenção e exclusão de dados enviados à OpenAI e à TypeSafe? A documentação técnica do Jev não informa; consultar as políticas de privacidade.
2. Qual é a lista final de sinais de alerta? Será definida ao anotar as primeiras vagas da base.

## Referências

- Pesquisa de apoio: `pesquisa-job-0048.md`
- Caso de referência: `caso-referencia-001-arq-backend-engineer.md`
- PRD relacionado: `job-0013-avaliacao-vaga-experiencia-gpt-luna-jev/prd-job-0013.md`
- TypeSafe AI, documentação do Jev: https://docs.typesafe.ai/
