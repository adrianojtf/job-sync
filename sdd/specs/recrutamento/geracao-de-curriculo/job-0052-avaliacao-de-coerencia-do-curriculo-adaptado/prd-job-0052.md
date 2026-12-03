# PRD JOB-0052 - Avaliação de coerência do currículo adaptado

## Visão Geral

Hoje a IA adapta o currículo para a vaga e o usuário revisa o rascunho antes de gerar o PDF. Nada diz se o texto adaptado **faz sentido**: se manteve os fatos do perfil, se não se contradiz e se as conquistas são críveis. Um currículo incoerente derruba a credibilidade do candidato numa entrevista, e o texto vai com o nome dele.

A funcionalidade adiciona o botão **Avaliar** na tela de revisão. Sob demanda, ele avalia o rascunho atual, incluindo as edições manuais, e mostra scores por seção e por dimensão. A avaliação é um aviso: nunca bloqueia a geração do PDF.

Usuário: candidato que adapta currículo para uma vaga. Valor: confiar no texto antes de enviá-lo e saber qual seção revisar.

## Objetivos

- Dar ao usuário um veredito de coerência do rascunho final em uma ação (clique), sem sair da tela de revisão.
- Apontar a seção do rascunho que precisa de revisão (resumo, cada experiência, competências).
- Reduzir o risco de afirmações que o perfil original não sustenta.

Métricas de sucesso:

- Latência da avaliação (do clique ao resultado) dentro do orçamento definido na Tech Spec (meta inicial: p95 abaixo de 15 s para um currículo de até 6 experiências; a confirmar com medição, como no JOB-0051).
- Taxa de uso do botão por rascunho revisado.
- Taxa de edições após a avaliação (indica que o aviso foi útil).
- Taxa de indisponibilidade do provedor (acompanhada, sem meta).

## Histórias de Usuário

- Como candidato, quero avaliar o rascunho antes de gerar o PDF, para saber se o texto adaptado é coerente.
- Como candidato, quero ver em qual seção está o problema, para corrigir só o que importa.
- Como candidato, quero reavaliar depois de editar, para confirmar que a correção funcionou.
- Como candidato, quero gerar o PDF mesmo com score baixo, porque a decisão final é minha.
- Como candidato, quero que a avaliação funcione sobre o texto que eu editei, não sobre o que a IA gerou no início.
- Caso extremo: o provedor de avaliação está fora do ar. Quero ser avisado e continuar o fluxo normalmente.

## Funcionalidades Principais

### Avaliação de coerência sob demanda

Analisa o rascunho em revisão comparando-o ao perfil estruturado de origem e à vaga-alvo. Cada seção recebe scores por dimensão. A avaliação existe só enquanto o usuário a mantém na tela; o texto avaliado não é persistido.

**Requisitos funcionais**

- RF1. A tela de revisão do currículo adaptado exibe o botão "Avaliar", disponível quando o rascunho tem origem em perfil estruturado.
- RF2. A avaliação só ocorre por clique do usuário. Nunca roda sozinha, nem ao abrir a tela, nem ao editar.
- RF3. A avaliação considera o rascunho atual do formulário, com as edições manuais ainda não salvas.
- RF4. Cada seção avaliada (resumo, cada experiência estruturada, competências) recebe scores de 0 a 100 por dimensão aplicável, com nível categórico e confiança, no mesmo formato das avaliações existentes.
- RF5. As dimensões são: fidelidade ao perfil original, coerência interna, plausibilidade das conquistas, aderência à vaga e consistência de idioma e tom. Cada seção recebe as dimensões que fazem sentido para ela (a Tech Spec define a matriz).
- RF6. O resultado mostra um score geral do rascunho e destaca as seções com score abaixo do limite de atenção.
- RF7. Para cada seção sinalizada, o resultado sugere uma ação de revisão em texto fixo por dimensão (por exemplo, "Confira se esta experiência descreve algo que consta no seu perfil").
- RF8. Score baixo nunca bloqueia a edição, o salvamento nem a geração do PDF.
- RF9. Reavaliar substitui o resultado anterior e mostra a variação do score geral.
- RF10. Resultados de seções antigas deixam de valer quando o usuário edita a seção. A tela indica "avaliação desatualizada" até nova avaliação.
- RF11. Com o provedor indisponível, a tela mostra mensagem clara e o fluxo continua. Sem chave do Jev configurada, o botão fica indisponível com explicação.
- RF12. O texto enviado ao provedor passa pela anonimização já usada nos adaptadores de geração.
- RF13. Reavaliar um rascunho idêntico, para a mesma vaga, não deve gerar nova cobrança de chamada ao provedor (ver Questões em Aberto).

## Experiência do Usuário

- O botão fica junto do painel de ATS na tela de revisão, com o mesmo padrão: ação sob demanda, estado de carregando, estado de erro e indicação de resultado desatualizado.
- O resultado aparece como painel lateral: score geral, lista de seções com score e nível, e a ação sugerida nas seções sinalizadas. Clicar na seção leva ao campo correspondente.
- Cores nunca são o único sinal: cada nível tem rótulo em texto (acessibilidade).
- O texto da interface explica que a avaliação mede coerência e fidelidade ao perfil, não é verificação factual externa nem garantia de aprovação.
- Prototipação visual: estender `sdd/prototipos/revisao_curriculo_adaptado_prototipo.html`.

## Restrições Técnicas de Alto Nível

- Provedor de avaliação: Jev (TypeSafe), o padrão das avaliações do projeto. Texto livre por OpenAI fica fora desta fase.
- Privacidade: o rascunho contém dados pessoais. O que sai para o provedor deve ser anonimizado. O texto avaliado não é persistido nem registrado em log.
- Desempenho: a avaliação não deve atrasar a adaptação nem a geração do PDF. Roda em requisição própria.
- Degradação: segue a regra existente, "score baixo não bloqueia e indisponibilidade não quebra o fluxo".
- Limitação a documentar: mede coerência e sustentação pelo perfil fornecido, sem verificar fatos externos (mesma ressalva de `consistencia_textual`).

## Fora de Escopo

- Justificativas em texto livre ou apontamento de frases por IA generativa (fase futura, via OpenAI).
- Correção automática do texto a partir da avaliação.
- Avaliação automática durante a adaptação ou ao abrir a tela.
- Rascunhos originados de PDF sem perfil estruturado (não há base de comparação confiável na revisão).
- Verificação factual externa (empresas, datas, certificações).
- Persistência do histórico de avaliações.
- Alteração das avaliações existentes (vaga, experiência, ATS).

## Questões em Aberto

1. Limite de latência: a meta inicial de 15 s (p95) precisa ser confirmada após o spike de medição.
2. Limite de atenção para "seção sinalizada" (proposta inicial: score abaixo de 60 ou confiança baixa). Valor a calibrar com casos reais, no padrão de `tests/avaliacao_analises`.
3. Cache de resultado idêntico (RF13): vale a complexidade no MVP ou fica para depois?
4. Rascunhos de PDF: aceitar avaliação sem fidelidade (só coerência interna e idioma) ou manter fora do escopo?
5. Ação sugerida: texto fixo por dimensão é suficiente ou o time quer sugestões específicas por seção na fase 2?

### Estado após a execução das tasks

- Questões 1 e 2 (latência e limite de atenção): abertas. Dependem de medição com o Jev real, que exige `TYPESAFE_API_KEY` e rede liberada. Scripts e gabaritos estão prontos; ver a tech spec, "Estado após a task 8.0".
- Questão 3 (cache): fora do MVP. O RF13 não foi implementado.
- Questão 4 (rascunhos de PDF): fora do MVP. O botão só aparece com rascunho de origem em perfil estruturado.
- Questão 5 (ação sugerida): o MVP usa texto fixo por dimensão. A decisão sobre sugestões específicas por seção fica para o time.
