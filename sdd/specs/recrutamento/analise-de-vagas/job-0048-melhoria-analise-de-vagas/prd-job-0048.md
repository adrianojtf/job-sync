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

Os itens abaixo vêm da leitura do código. Ainda não foram medidos com vagas reais (ver Questões em Aberto).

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

- Representar o peso de cada requisito: obrigatório, desejável ou diferencial.
- Calcular o ATS/match ponderando por peso, por nível exigido e por evidência no currículo.
- Eliminar os falsos positivos e falsos negativos de F3 e F4.
- Mostrar ao candidato o que é eliminatório, o que é diferencial e o que falta.
- Decidir com dados se o Jev entra nas análises, e em quais.
- Criar uma base de vagas de referência anotadas à mão para medir a qualidade das análises.

Metas a confirmar na Tech Spec, após a medição da linha de base:

- Concordância com a anotação manual dos pesos de, no mínimo, 85% dos requisitos da base de referência.
- Zero falsos positivos por palavra contida em outra (caso "Java"/"JavaScript").

## Histórias de Usuário

1. Como candidato, quero saber quais requisitos da vaga são obrigatórios e quais são desejáveis, para priorizar o que ajustar.
2. Como candidato, quero que a nota de aderência pese mais os requisitos obrigatórios, para que ela reflita a chance real de passar na triagem.
3. Como candidato, quero que "PostgreSQL" no meu currículo cubra "Postgres" na vaga, para não receber alertas falsos.
4. Como candidato, quero ver se faltou o requisito ou se ele aparece sem evidência de uso, para saber se preciso ajustar a redação ou admitir uma lacuna.
5. Como candidato, quero ver a senioridade e os anos de experiência pedidos, para saber se estou no nível da vaga.
6. Como candidato, quero que uma vaga com requisitos mal extraídos seja sinalizada, para não confiar em uma nota 100 sem base.

## Funcionalidades Principais

### 1. Peso e nível dos requisitos (análise 1)

Cada requisito extraído passa a informar importância (obrigatório, desejável ou diferencial), nível ou anos de experiência pedidos, quando houver, e o trecho do anúncio que justifica essa classificação.

Requisitos funcionais:

1. O sistema deve classificar cada requisito como obrigatório, desejável ou diferencial.
2. O sistema deve extrair anos de experiência e nível pedidos, quando o anúncio os citar.
3. O sistema deve associar cada requisito ao trecho do anúncio que o originou, para auditoria.
4. Quando o anúncio não indicar importância, o sistema deve marcar o requisito como "não informado" e aplicar um peso padrão documentado.
5. O sistema deve extrair a senioridade da vaga (por exemplo júnior, pleno, sênior) quando houver sinal no texto.
6. O sistema deve ampliar as categorias para incluir, no mínimo, banco de dados, idioma, formação e soft skill.
7. O sistema não deve inventar requisitos que não estejam no texto.

### 2. ATS/match ponderado (análise 3)

Requisitos funcionais:

8. A nota deve ponderar cada requisito pelo seu peso. Requisito obrigatório ausente deve reduzir a nota mais do que um desejável ausente.
9. O sistema deve considerar requisitos implícitos e ambíguos de forma separada, sem misturá-los ao cálculo dos explícitos (ou documentar a regra adotada).
10. A comparação deve casar a tecnologia como palavra inteira, nunca como parte de outra palavra.
11. O sistema deve reconhecer sinônimos e variações de nome de uma mesma tecnologia.
12. O sistema deve classificar cada requisito como: coberto com evidência, coberto sem evidência de uso, equivalente ou ausente.
13. O sistema deve comparar anos e nível exigidos com o que o currículo demonstra, sinalizando a diferença.
14. Quando a extração não encontrar requisitos, o sistema deve sinalizar "análise inconclusiva" em vez de nota 100.
15. O resultado deve listar separadamente os obrigatórios ausentes, os desejáveis ausentes e os diferenciais ausentes.
16. A nota deve vir com a explicação dos fatores que a compõem.

### 3. Avaliação do anúncio orientada à decisão (análise 2)

Requisitos funcionais:

17. A avaliação do anúncio deve manter as dimensões atuais e acrescentar dimensões úteis à decisão de se candidatar, como clareza sobre senioridade, presença de informações de remuneração e modalidade de trabalho, e sinais de alerta (exigências desproporcionais, descrição genérica). A lista final de dimensões será fechada com o usuário (ver Questões em Aberto).
18. O score geral deve poder ponderar as dimensões, com pesos definidos e documentados.
19. A avaliação deve continuar não bloqueante.

### 4. Estudo de viabilidade do Jev

O Jev devolve decisões estruturadas (score ordinal de 0 a 4, probabilidades por nível e confiança), sem texto livre. O produto já o usa nessa forma na avaliação do anúncio. A hipótese a validar é que ele serve para decisões categóricas e ordinais, e não para extrair a lista de requisitos.

Requisitos funcionais:

20. O estudo deve avaliar o Jev para: classificar a importância de um requisito, estimar a senioridade da vaga, estimar o nível de evidência de um requisito no currículo e pontuar sinais de alerta.
21. O estudo deve comparar o Jev com a alternativa atual (GPT) na base de referência, medindo concordância com a anotação manual, consistência entre execuções repetidas, latência e custo por análise.
22. O estudo deve registrar o resultado (viável, viável com ressalvas ou inviável) por caso de uso, com os números que o sustentam.
23. O sistema só deve adotar o Jev em um caso de uso se o estudo mostrar ganho mensurável sobre a alternativa atual.

### 5. Base de vagas de referência

Requisitos funcionais:

24. Deve existir um conjunto de vagas reais anotadas à mão (requisitos, pesos, senioridade), usado para medir acerto antes e depois das mudanças.
25. A base deve ter vagas variadas: diferentes senioridades, com e sem indicação de importância, em português e em inglês.
26. A base deve ser versionada no repositório, com dados pessoais removidos.

## Experiência do Usuário

- O resultado do ATS/match mostra os requisitos agrupados por importância e por situação (coberto, sem evidência, equivalente, ausente).
- A nota geral vem acompanhada da explicação. Cada ausência mostra se é eliminatória.
- Análise inconclusiva aparece com mensagem clara, sem nota numérica enganosa.
- O score continua sendo informativo. Ele não é apresentado como garantia de aprovação.
- Qualquer mudança de interface depende da decisão sobre o escopo (ver Questões em Aberto). Na ausência de decisão, a primeira entrega cobre API e backend.

## Restrições Técnicas de Alto Nível

- Manter a separação entre domínio, camada de aplicação e adapters, como no restante do projeto.
- Preservar a compatibilidade dos contratos atuais da API, ou versionar a mudança de contrato.
- Vagas e currículos contêm dados pessoais e são enviados a provedores externos de IA. A base de referência deve ter os dados pessoais removidos.
- O Jev só entra onde o estudo de viabilidade aprovar. O fluxo atual não pode depender dele para funcionar (comportamento atual: sem chave, as avaliações ficam indisponíveis e a adaptação continua).
- Metas de latência e custo por análise serão definidas a partir da linha de base medida.

## Fora de Escopo

- Alteração da interface (frontend e Streamlit), salvo decisão em contrário.
- Coleta de dados externos de mercado, como salário médio por cargo.
- Bloquear candidatura ou adaptação com base na nota.
- Verificar a veracidade do currículo em fontes externas.
- Reescrever o currículo automaticamente a partir do resultado.
- Redesenhar a extração de vaga por link (JOB-0047) ou a descoberta de vagas (JOB-0007).

## Premissas adotadas

Estas premissas vieram das sugestões da fase de perguntas e não foram confirmadas por completo:

- Código `JOB-0048` e diretório `analise-de-vagas`.
- Interface fora de escopo na primeira entrega.
- Jev avaliado por viabilidade, sem compromisso de adoção.

## Questões em Aberto

1. Há uma vaga e um resultado concreto que você considerou errado? Ela serve como primeiro caso de teste.
2. Quais critérios de mercado entram na análise 2: senioridade, modalidade, tipo de contrato, salário, benefícios, sinais de alerta?
3. A nota do ATS deve considerar apenas requisitos técnicos ou também idioma, formação e soft skills?
4. Qual é o uso principal do resultado: decidir se candidata, orientar a adaptação do currículo ou ordenar vagas na descoberta (JOB-0007)?
5. Existem vagas salvas no banco ou em `files_examples` que possam compor a base de referência? Quantas vagas anotadas são viáveis (sugestão inicial: 30 a 50)?
6. Quem anota os pesos da base de referência? Se for só o autor, a concordância mede o seu critério, não o do mercado.
7. A documentação do Jev (https://docs.typesafe.ai/) permite entradas de estado estruturadas (currículo mais requisito) e qual é o limite de tamanho? Não verifiquei isso nesta etapa.
8. Quais são os requisitos de retenção e exclusão de dados enviados a provedores externos? (questão herdada do JOB-0013)

## Referências

- PRD relacionado: `sdd/specs/recrutamento/analise-de-vagas/job-0013-avaliacao-vaga-experiencia-gpt-luna-jev/prd-job-0013.md`
- TypeSafe AI, documentação do Jev: https://docs.typesafe.ai/
- Código analisado: `src/jobsync/ats_score/domain/calcular_ats_score_service.py`, `src/jobsync/vaga/domain/analise_vaga.py`, `src/jobsync/vaga/adapters/job_description_analyzer_client.py`, `src/jobsync/vaga/adapters/avaliador_descricao_vaga_jev_client.py`
