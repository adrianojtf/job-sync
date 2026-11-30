# Documento de Requisitos de Produto (PRD)

- **Código**: `JOB-0048`
- **Módulo**: `recrutamento`
- **Subsistema**: `analise-de-vagas`
- **Resumo da funcionalidade**: `melhoria-analise-de-vagas`
- **Status**: Rascunho

## Visão Geral

O candidato usa a análise de vaga para decidir se vale a pena se candidatar e o que mudar no currículo. Hoje essa análise não reflete como o mercado avalia uma vaga: todo requisito pesa igual, a comparação com o currículo é por texto literal e a nota final não distingue o que é eliminatório do que é diferencial.

Este PRD propõe reestruturar as três análises existentes (extração de requisitos, avaliação do anúncio e ATS/match) em torno de um modelo em que cada requisito tem peso, nível exigido e evidência no currículo. O foco principal é a análise 3 (ATS/match). O PRD também avalia a viabilidade de usar o Jev (TypeSafe AI) nessas análises.

## Diagnóstico: pontos de falha identificados no código

Os itens vêm da leitura do código. F1, F3, F4, F5 e F7 foram confirmados no caso de referência 001 (`caso-referencia-001-arq-backend-engineer.md`): a nota atual foi 40, com falso negativo para "REST APIs" contra "RESTful APIs", falso negativo para "Java 25" e falso positivo de "Java" em "JavaScript". A pesquisa de apoio está em `pesquisa-job-0048.md`.

| # | Falha | Efeito para o candidato |
|---|---|---|
| F1 | `RequisitoTecnico` não tem peso. Obrigatório e desejável valem o mesmo na nota. | Currículo sem um diferencial perde tanto quanto currículo sem o requisito eliminatório. |
| F2 | O ATS só considera requisitos do tipo `EXPLICITO`. Requisitos `IMPLICITO` e `AMBIGUO` são ignorados. | A nota ignora parte do que a vaga pede. |
| F3 | A cobertura é por substring (`nome in conteudo`). "Java" casa com "JavaScript"; nomes curtos como "Go", "R" e "C" casam dentro de outras palavras. | Falsos positivos que inflam a nota. |
| F4 | Não há equivalência de sinônimos. "Postgres" e "PostgreSQL", "K8s" e "Kubernetes" não casam. | Falsos negativos que reduzem a nota sem motivo. |
| F5 | Sem requisitos explícitos, a nota é 100. | Vaga mal extraída parece aderência perfeita. |
| F6 | O requisito não tem anos de experiência, nível de senioridade ou contexto de uso. | "5 anos de Python" e "noções de Python" geram o mesmo resultado. |
| F7 | O ATS mede presença da palavra, não evidência de uso. Uma tecnologia em uma lista de skills conta como uma usada por anos. | A nota não mostra a profundidade da experiência. |
| F8 | As categorias são pobres. "Banco de dados" cai em `OUTRA`; idioma, formação e soft skills não existem. | Requisitos relevantes ficam sem tratamento próprio. |
| F9 | O prompt de extração proíbe inferir. O modelo não extrai nível exigido nem obrigatório/desejável. | A informação de peso não existe nos dados. |
| F10 | A avaliação do anúncio (Jev) mede a qualidade do texto (completude, clareza, relevância, inclusão), não a vaga. O score geral é média simples. | O resultado ajuda pouco a decidir se candidatar. |
| F11 | Não há conjunto de vagas anotadas à mão para medir acerto das análises. | Não há como provar que uma mudança melhorou o resultado. |

## Objetivos

- Representar a importância de cada requisito em quatro níveis: obrigatório, esperado, desejável e contexto. A importância é inferida do texto (seção, repetição, tom) e nunca depende só de palavras como "obrigatório".
- Calcular o ATS/match ponderando por peso, por nível exigido e por evidência no currículo.
- Eliminar os falsos positivos e falsos negativos de F3 e F4.
- Decidir com dados se o Jev entra nas análises, e em quais.
- Criar uma base de vagas de referência anotadas à mão para medir a qualidade das análises.

Metas a confirmar na Tech Spec:

- Concordância com a anotação manual da importância de, no mínimo, 85% dos requisitos da base de referência.
- Zero falsos positivos por palavra contida em outra e zero falsos negativos por sinônimo ou versão no caso 001 ("JavaScript", "RESTful APIs", "Java 25").
- No caso 001, a análise deve apontar a formação (tecnólogo contra bacharelado) como obrigatório parcial e TDD como ausente.

## Histórias de Usuário

1. Como candidato, quero saber quais requisitos da vaga são obrigatórios e quais são desejáveis, para priorizar o que ajustar.
2. Como candidato, quero que a nota de aderência pese mais os requisitos obrigatórios, para que ela reflita a chance real de passar na triagem.
3. Como candidato, quero que "PostgreSQL" no meu currículo cubra "Postgres" na vaga, para não receber alertas falsos.
4. Como candidato, quero ver se faltou o requisito ou se ele aparece sem evidência de uso, para saber se preciso ajustar a redação ou admitir uma lacuna.
5. Como candidato, quero ver a senioridade e os anos de experiência pedidos, para saber se estou no nível da vaga.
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

### 3. Avaliação do anúncio orientada à decisão (análise 2)

Requisitos funcionais:

21. Além das dimensões atuais, a análise do anúncio deve informar se estão informados ou não: senioridade, modalidade de trabalho, tipo de contrato, remuneração e benefícios. Deve também avaliar sinais de alerta (exigência desproporcional, descrição genérica).
22. O score geral deve poder ponderar as dimensões, com pesos definidos e documentados.
23. A avaliação deve continuar não bloqueante.

### 4. Estudo de viabilidade do Jev

O Jev devolve decisões estruturadas (score ordinal, probabilidades e confiança), sem texto livre, e não faz conta. Hipótese a validar: o GPT extrai os requisitos; o Jev classifica a importância (Choice) e a evidência no currículo (Score); o código calcula anos de experiência e a nota.

Requisitos funcionais:

24. O estudo deve avaliar o Jev para: classificar a importância de um requisito, estimar a senioridade da vaga, estimar o nível de evidência de um requisito no currículo e pontuar sinais de alerta. Anos de experiência ficam fora do Jev.
25. O estudo deve comparar o Jev com a alternativa atual (GPT) na base de referência, medindo concordância com a anotação manual, consistência entre execuções repetidas, latência e custo por análise.
26. O estudo deve registrar o resultado (viável, viável com ressalvas ou inviável) por caso de uso, com números.
27. O sistema só deve adotar o Jev em um caso de uso se o estudo mostrar ganho mensurável sobre a alternativa atual.

### 5. Base de vagas de referência

Requisitos funcionais:

28. Deve existir uma base de vagas reais anotadas à mão (requisitos, importância, senioridade) para medir acerto antes e depois das mudanças. A meta inicial é de 10 vagas, enviadas pelo autor em sequência, cada uma anotada de forma independente pelo autor e pelo assistente, com divergências decididas pelo autor.
29. A base deve ter vagas variadas: diferentes senioridades, com e sem indicação de importância, em português e em inglês. O caso 001 é a primeira entrada.
30. A base deve ser versionada no repositório, com dados pessoais removidos.

## Experiência do Usuário

- O resultado do ATS/match agrupa os requisitos por importância e por situação (coberto com evidência, citado, adjacente, ausente).
- A nota geral vem acompanhada da explicação. Cada ausência mostra se é eliminatória.
- Análise inconclusiva aparece com mensagem clara, sem nota numérica enganosa.
- O score é informativo, não garantia de aprovação.
- A primeira entrega cobre API e backend; interface fica fora de escopo.

## Restrições Técnicas de Alto Nível

- Manter a separação entre domínio, camada de aplicação e adapters, como no restante do projeto.
- Preservar os contratos atuais da API, ou versionar a mudança.
- Vagas e currículos contêm dados pessoais enviados a provedores externos de IA. Nome, e-mail, telefone e links pessoais devem ser removidos do currículo antes do envio. A base de referência não pode conter dados pessoais.
- Limites do Jev (documentação oficial, `jev-1.14.0`): 64 mil tokens por requisição e 32 mil por pergunta; contagem, aritmética e comparação de datas ficam no código; enviar só o trecho relevante do currículo por pergunta.
- O Jev só entra onde o estudo de viabilidade aprovar. O fluxo atual não pode depender dele para funcionar (comportamento atual: sem chave, as avaliações ficam indisponíveis e a adaptação continua).

## Fora de Escopo

- Alteração da interface (frontend e Streamlit) na primeira entrega.
- Coleta de dados externos de mercado, como salário médio por cargo.
- Bloquear candidatura ou adaptação com base na nota.
- Verificar o currículo em fontes externas ou reescrevê-lo automaticamente.
- Redesenhar a extração por link (JOB-0047) ou a descoberta de vagas (JOB-0007).

## Premissas adotadas

- Código `JOB-0048` e subsistema `analise-de-vagas`.
- O autor confirmou: quatro níveis de importância, nota com skills, cargo, formação, certificações e anos, uso principal na adaptação do currículo, análise do anúncio ampliada, remoção de dados pessoais antes do envio.
- Jev avaliado por viabilidade, sem compromisso de adoção.

## Questões em Aberto

1. Quais são os requisitos de retenção e exclusão de dados enviados à OpenAI e à TypeSafe? A documentação técnica do Jev não informa; consultar as políticas de privacidade.
2. Qual é a lista final de sinais de alerta? Será definida ao anotar as primeiras vagas da base.

## Referências

- Pesquisa de apoio: `pesquisa-job-0048.md`
- Caso de referência: `caso-referencia-001-arq-backend-engineer.md`
- PRD relacionado: `sdd/specs/recrutamento/analise-de-vagas/job-0013-avaliacao-vaga-experiencia-gpt-luna-jev/prd-job-0013.md`
- TypeSafe AI, documentação do Jev: https://docs.typesafe.ai/
