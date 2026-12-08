# PRD JOB-0053 - Veracidade e qualidade do currículo adaptado

## Visão Geral

Hoje o job-sync adapta o currículo-mestre para uma vaga e gera um PDF que passa no filtro de palavras-chave do ATS. Uma revisão crítica do currículo gerado para a vaga "Desenvolvedor Backend Java Sênior" (Kron Digital) mostrou que o resultado tem problemas que um recrutador ou entrevistador técnico percebe: conquistas repetidas entre cargos, frases forçadas para encaixar palavras da vaga, lista de competências com repetições e itens não técnicos, requisitos obrigatórios ausentes sem aviso e um requisito de idioma incompatível sem alerta.

O sistema otimiza a densidade de palavras-chave da vaga. O resultado esperado é outro: cada tecnologia e cada métrica do currículo tem evidência no perfil-mestre, e as lacunas são reportadas ao usuário, não escondidas nem inventadas.

Usuário: candidato que adapta o currículo para vagas. Valor: enviar um currículo que resiste a uma entrevista técnica e saber, antes de enviar, o que a vaga pede e o perfil não mostra.

## Objetivos

- Eliminar, para qualquer vaga, os achados A1 a A19 da revisão crítica que o sistema pode resolver (ver "Fora de Escopo" para os que dependem de dados do usuário).
- Garantir que toda tecnologia e toda métrica do currículo gerado tenha origem rastreável no perfil.
- Tornar as lacunas (requisito obrigatório ausente, idioma abaixo do nível, versão não confirmada) visíveis e acionáveis antes do PDF.
- Entregar um currículo mais curto e mais bem enquadrado (título, tamanho, ordem).

Métricas de sucesso:

- Zero conquista com a mesma métrica em mais de um cargo, sem confirmação do usuário.
- Zero item duplicado por sinônimo ou item não técnico na seção de competências, medido em um conjunto de vagas de referência.
- Todo requisito obrigatório ausente, idioma abaixo do nível ou versão não confirmada aparece como pendência crítica (cobertura de 100% nos casos de teste).
- Currículo com até 2 páginas para um perfil de até 10 anos de experiência (meta inicial, a confirmar com casos reais).
- Taxa de uso de "gerar mesmo assim" com pendência crítica (acompanhada, sem meta).

## Histórias de Usuário

- Como candidato, quero que o currículo cite só tecnologias e números que o meu perfil sustenta, para responder a qualquer pergunta na entrevista.
- Como candidato, quero ser avisado quando a vaga pede algo que meu perfil não mostra, para decidir se tenho essa experiência ou se aceito a lacuna.
- Como candidato, quero ser avisado quando meu nível de idioma está abaixo do exigido, para decidir se me candidato.
- Como candidato, quero que cargos da mesma empresa mostrem a evolução de escopo, para o recrutador ver minha progressão.
- Como candidato, quero um título abaixo do meu nome alinhado à vaga, para o recrutador e o ATS compararem com o anúncio.
- Como candidato, quero um currículo curto, com os cargos antigos resumidos, para o recrutador ler o que importa primeiro.
- Como candidato, quero que o PDF tenha telefone, cidade e um link do LinkedIn que funcione, para ser contatado.
- Como candidato, quero gerar o PDF mesmo com pendências, porque a decisão final é minha.
- Caso extremo: a vaga não pede idioma, ou o perfil não tem o nível em escala CEFR. O sistema não deve inventar o nível nem bloquear o fluxo.

## Funcionalidades Principais

### F1. Competências limpas

Mostra só tecnologias com evidência no perfil, em forma canônica e sem repetição.

**Requisitos funcionais**

- RF1. A seção de competências contém apenas itens técnicos (linguagens, frameworks, bancos, ferramentas, práticas de engenharia). Itens de domínio de negócio e habilidades não técnicas ficam de fora.
- RF2. Sinônimos e variações de grafia do mesmo item aparecem uma vez, na forma canônica (por exemplo, "PostgreSQL" e "Postgres").
- RF3. A grafia segue um padrão único de caixa e acentuação.
- RF4. Skills das experiências só entram em competências se passarem pelas mesmas regras de evidência que os demais itens.
- RF5. Um termo da vaga sem evidência no perfil nunca entra em competências.

### F2. Evidência e unicidade das conquistas

Cada conquista e cada métrica pertence a um cargo.

**Requisitos funcionais**

- RF6. O sistema nunca propõe métrica, volume ou número que o usuário não informou.
- RF7. A mesma métrica não aparece em mais de um cargo do currículo, a menos que o usuário confirme.
- RF8. Quando há mais de um cargo na mesma empresa, o sistema diferencia o escopo de cada um e avisa se as responsabilidades são quase idênticas.
- RF9. O resumo profissional cita uma métrica no máximo uma vez e não a repete literalmente de um cargo.

### F3. Pendências e checkpoint antes do PDF

Reúne o que a vaga pede e o perfil não sustenta.

**Requisitos funcionais**

- RF10. Requisito obrigatório sem evidência no perfil gera pendência crítica, com pergunta ao usuário sobre experiência.
- RF11. Requisito de idioma com nível mínimo e nível do perfil abaixo dele gera pendência crítica. O sistema não altera nem arredonda o nível do usuário.
- RF12. Versão exigida pela vaga (por exemplo, "Java 11+") que o perfil não cita gera pendência para confirmação.
- RF13. Outras observações (métrica fraca, voz e tempo verbal misturados, datas sobrepostas, projeto pessoal em destaque) geram pendência de atenção.
- RF14. O PDF só é gerado após o usuário reconhecer as pendências críticas ("gerar mesmo assim"). Pendência de atenção nunca bloqueia.

### F4. Adição rápida de skill mais segura

**Requisitos funcionais**

- RF15. A confirmação de que o usuário usou a tecnologia vale por experiência, não por lote.
- RF16. Por padrão, só a experiência mais recente compatível vem marcada.
- RF17. A reescrita proposta mostra o antes e o depois, e o sistema recusa a que insere a tecnologia em frase onde ela não cabe.
- RF18. Cada skill adicionada registra a origem (informada, extraída ou adicionada pelo ATS).

### F5. Redação consistente

**Requisitos funcionais**

- RF19. Todas as frases do currículo seguem uma voz uniforme: verbo de ação, sem sujeito explícito.
- RF20. O tempo verbal segue o estado do cargo: presente para o cargo atual, passado para cargo encerrado.
- RF21. Períodos aparecem no idioma alvo, sem alterar as datas do perfil.

### F6. Enquadramento

**Requisitos funcionais**

- RF22. O currículo mostra um título sob o nome, derivado do cargo-alvo, editável na revisão. O usuário confirma o título antes do PDF.
- RF23. O tamanho segue um orçamento: cargos recentes têm mais detalhe, cargos antigos e de outra área são resumidos.
- RF24. Experiências marcadas como projeto pessoal são sinalizadas na revisão e comprimidas quando não são relevantes para a vaga. A ordem cronológica não muda sozinha.

### F7. Contato e metadados

**Requisitos funcionais**

- RF25. O cabeçalho do PDF mostra telefone e cidade/UF, quando o perfil os tem.
- RF26. O link do LinkedIn é válido e utilizável em ATS (URL normalizada).
- RF27. Os metadados do PDF (título, autor, criador) refletem o candidato e o cargo, sem o valor padrão da biblioteca.

### F8. Perguntas para completar o perfil

**Requisitos funcionais**

- RF28. O sistema pergunta por produtos e sistemas nomeados de uma experiência, pela stack do cargo atual e pela versão de uma tecnologia, e guarda a resposta no perfil.
- RF29. Respostas só entram no currículo após a confirmação do usuário.

## Experiência do Usuário

- As pendências aparecem no bloco "pontos para conferir" da tela de revisão, com severidade (crítica ou atenção) em texto, não só em cor.
- Pendência crítica oferece uma ação direta: responder à pergunta, adicionar a skill com confirmação ou reconhecer a lacuna.
- O botão de gerar o PDF explica quantas pendências críticas restam e permite "gerar mesmo assim".
- O perfil ganha campos de título profissional, telefone, cidade/UF, nível CEFR do idioma, tipo de experiência (emprego ou projeto pessoal) e produtos.
- Acessibilidade: rótulos de severidade em texto, foco gerenciado nos diálogos, mensagens claras de erro.
- Prototipação: estender `sdd/prototipos/revisao_curriculo_adaptado_prototipo.html`.

## Restrições Técnicas de Alto Nível

- Privacidade: dados pessoais continuam anonimizados antes de irem a provedores de IA. Telefone, cidade e produtos entram no mesmo tratamento.
- Veracidade: regras de evidência ficam em código de domínio, determinísticas. O prompt sozinho não basta.
- Compatibilidade: dados de perfil existentes continuam válidos (migração sem perda).
- Layout do PDF: uma coluna, títulos de seção padrão, texto extraível na ordem certa e nome de arquivo atual permanecem.
- Desempenho: a adaptação não deve piorar de forma relevante em latência. A medição segue o padrão do JOB-0051.
- Degradação: se a IA estiver indisponível, as regras determinísticas continuam valendo e o fluxo continua.

## Fora de Escopo

- Inventar ou inferir dado que o usuário não informou: nomes de produto, framework de um cargo, versão, nível de idioma ou métrica.
- Alterar cargo, empresa ou datas do perfil. O sistema só valida e formata.
- Corrigir o conteúdo do perfil-mestre do usuário. Itens contaminados por adições anteriores são avisados, não apagados.
- Reordenar experiências automaticamente.
- Garantia de aprovação em ATS ou em entrevista.
- Mudança do cálculo do score ATS além da comparação de nível de idioma.
- Verificação factual externa.

## Questões em Aberto

1. Mapa entre os níveis atuais de idioma (básico a nativo) e CEFR: o sistema não deve decidir "Intermediário = B1 ou B2". Proposta: pedir o nível CEFR no perfil. Tratamento do perfil existente sem CEFR a definir.
2. Orçamento de tamanho: meta de 2 páginas e regras de corte por antiguidade e relevância a calibrar com casos reais.
3. Limite de similaridade de conquistas entre cargos (RF7): valor inicial a calibrar, no padrão do JOB-0052.
4. Ferramenta para auditar skills do perfil-mestre que não vieram do usuário: avisar apenas ou oferecer limpeza em fase futura?
5. Lista de itens técnicos versus não técnicos (RF1): lista fixa no catálogo ou classificação por IA com revisão do usuário?
6. Causa do aviso de Kubernetes ausente na vaga de referência: confirmar com a análise salva se o requisito foi agrupado como alternativa a Docker.
