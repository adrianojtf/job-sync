# Documento de Requisitos de Produto (PRD)

- **Código**: `JOB-0049`
- **Módulo**: `recrutamento`
- **Subsistema**: `geracao-de-curriculo`
- **Resumo da funcionalidade**: `edicao-guiada-por-ats`
- **Status**: Rascunho

## Visão Geral

Hoje o candidato responde a perguntas antes de ver qualquer currículo. As perguntas (JOB-0043) vêm da vaga e do perfil e sempre terminam em uma conquista. O ATS é um botão separado: roda sobre o perfil ou o PDF, não sobre o currículo adaptado, e seu resultado só é exibido.

Este PRD inverte a ordem. O sistema gera o currículo adaptado ao avançar e abre direto na tela de edição. Nessa tela o ATS avalia o adaptado, e o resultado guia a melhoria: cada achado indica o que falta, onde o item cabe e que tipo de evidência pede. O candidato usa o botão **Elucidar e melhorar** em cada experiência, no perfil (resumo) e nas tecnologias. Toda alteração aplicada refaz o ATS.

Analogia: hoje o candidato passa por uma entrevista antes de ver o currículo. No novo fluxo ele recebe o currículo primeiro, e um revisor ao lado aponta o que falta, pergunta só o necessário e mostra a nota subir.

Depende da JOB-0048 (ATS ponderado, que já distingue ajuste de redação de lacuna real), da JOB-0045 (quatro blocos por experiência), da JOB-0042 (banco de conquistas) e da JOB-0034 (sugestões de IA por seção). Substitui a etapa de perguntas antes da geração da JOB-0043 e reaproveita sua lógica de elucidação.

## Objetivos

- O candidato vê o currículo adaptado sem responder a nenhuma pergunta antes.
- O ATS avalia o currículo adaptado em edição, e a nota reflete o texto atual.
- Cada achado do ATS aponta o destino do conteúdo novo: conquista, responsabilidade, contexto ou skill.
- O candidato melhora experiências, perfil e tecnologias com o mesmo padrão de elucidação.
- O candidato vê o efeito de cada alteração na nota.
- Nenhum número ou fato entra no texto sem que o candidato o tenha informado.

Como medir o sucesso (metas a confirmar na Tech Spec):

- Em avaliação manual com ao menos duas vagas e um perfil com lacunas, 100% dos achados vêm com destino e experiência alvo, e o destino sugerido é aceito sem troca na maioria dos casos.
- Nenhuma frase gerada traz número ou resultado que o candidato não informou.
- A nota é reavaliada quando o candidato pede, e a variação aparece na tela. Nada reavalia sozinho.
- Nenhuma regressão nos testes das JOB-0034, JOB-0042, JOB-0045 e JOB-0048.

## Histórias de Usuário

Persona principal: **candidato** que adapta o currículo a uma vaga e quer fechar as lacunas apontadas pelo ATS.

1. Como candidato, quero ver o currículo adaptado assim que informo a vaga, para decidir o que melhorar com o resultado na mão.
2. Como candidato, quero que o ATS avalie o currículo que estou editando, para a nota refletir o texto atual.
3. Como candidato, quero que cada achado diga onde o conteúdo cabe (conquista, responsabilidade, contexto ou skill), para não escrever no campo errado.
4. Como candidato, quero usar "Elucidar e melhorar" em uma experiência, para responder só ao que falta nela.
5. Como candidato, quero que o uso de uma tecnologia entre como responsabilidade, com a pergunta se há uma conquista mensurável, para não ser forçado a inventar métrica.
6. Como candidato, quero editar o texto gerado e clicar em "Melhorar" para a IA refinar a minha edição, para manter o controle do texto.
7. Como candidato, quero que uma tecnologia citada na resposta vire skill quando for o caso, para o currículo refletir o que usei.
8. Como candidato, quero aplicar o mesmo processo ao resumo e às tecnologias.
9. Como candidato, quero ver a nota antes e depois de cada melhoria, para saber o que funcionou.
10. Como candidato, quero escolher no perfil se o conteúdo novo é gravado nele, para reaproveitar em outras vagas.

Casos extremos:

- ATS inconclusivo (JOB-0048, requisito 16): sem nota, e o botão "Elucidar e melhorar" segue disponível por seção.
- Achado sem experiência compatível: o sistema não cria experiência, e o candidato escolhe uma existente ou ignora o achado.
- Candidato responde "não" ou ignora o achado: o tema não entra no currículo.
- Currículo vindo de PDF sem experiências estruturadas: o fluxo guiado se aplica só ao resumo e às tecnologias. Seções em texto livre mantêm a sugestão de IA atual.
- Falha do ATS ou da IA: a edição continua, sem nota ou sem sugestão, e o PDF pode ser gerado.
- A resposta repete uma conquista já guardada: o aviso de duplicidade da JOB-0042 aparece.

## Funcionalidades Principais

### 1. Geração imediata e tela de edição

1. Ao avançar com o link ou os dados da vaga, o sistema deve gerar o currículo adaptado e abrir a tela de edição, sem etapa de perguntas antes.
2. A tela de edição mantém o aviso de veracidade e todas as edições atuais.
3. O PDF continua sendo gerado só ao confirmar.

### 2. ATS sobre o currículo adaptado

4. Ao abrir a edição, o sistema deve avaliar o currículo adaptado contra a vaga e mostrar a nota e os achados.
5. O ATS deve avaliar o texto atual da edição, inclusive o que ainda não foi salvo.
6. A nota deve ser reavaliada **só sob pedido do candidato** (botão "Reavaliar"); a análise inicial roda ao abrir a edição. Aplicar uma melhoria ou editar um campo não reavalia sozinho, porque cada análise chama a IA e demora. Depois de aplicar uma melhoria, a tela avisa que a nota está desatualizada. *Decisão revisada depois da primeira versão: o desenho original reavaliava ao aplicar e ao sair de um campo.*
7. A tela deve mostrar a nota anterior e a nova após cada reavaliação.
8. Cada achado deve informar: o requisito, se é ajuste de redação ou lacuna real (JOB-0048), o **destino** sugerido, o **tipo de evidência** e a **experiência alvo**.
9. O destino pode ser conquista, responsabilidade, contexto ou skill. O tipo de evidência é **resultado** (algo mudou) ou **uso** (algo foi aplicado).
10. O candidato deve poder trocar o destino sugerido antes de aplicar.

### 3. Elucidar e melhorar

11. Cada experiência, o resumo e as tecnologias devem ter o botão "Elucidar e melhorar".
12. O botão lê o conteúdo atual e os achados do ATS daquele item e pergunta apenas o que falta.
13. Por padrão, o uso de uma tecnologia ou prática entra como **responsabilidade**. O sistema deve então perguntar se existe uma conquista mensurável a informar, sem obrigar a resposta.
14. A IA deve redigir um texto a partir da resposta, sem acrescentar fato, número ou resultado que o candidato não informou. Sem número informado, o texto não traz número.
15. A resposta pode gerar mais de um destino (por exemplo, uma responsabilidade e uma skill). Cada parte aparece separada, e o candidato aceita ou descarta cada uma.
16. O texto redigido deve ser editável, e o candidato pode usar "Melhorar" sobre a própria edição.
17. Quando a resposta cita uma tecnologia que não está nas skills da experiência, o sistema deve propor adicioná-la como skill, e o candidato confirma.
18. Só o conteúdo que o candidato aprova entra no currículo.
19. Em "Não" ou "Prefiro não responder", o tema não entra no currículo daquela geração.

### 4. Perfil e tecnologias

20. O botão do resumo deve usar achados do ATS ligados ao perfil profissional e à aderência geral à vaga.
21. O botão das tecnologias deve usar achados de tecnologias ausentes ou só citadas. A pergunta é "onde você usou isso?", e a confirmação vincula a skill a uma experiência.
22. Tecnologias da vaga sem uso confirmado não são adicionadas (JOB-0048, requisito 20).

### 5. Gravação no perfil

23. O perfil deve ter uma configuração que define se o conteúdo novo informado na edição é gravado nele. O valor padrão é gravar.
24. Com a configuração ligada, o conteúdo aprovado (conquista, responsabilidade, contexto ou skill) é gravado na experiência correspondente do perfil e passa a valer em outras vagas.
25. O conteúdo gravado mantém a origem "elucidação guiada pelo ATS". Conquistas seguem o banco da JOB-0042.
26. Com a configuração desligada, o conteúdo vale só para o currículo adaptado em edição.

### 6. Fluxo anterior

27. A etapa de perguntas antes da geração (JOB-0043) deixa de existir no fluxo de ajustar vaga. A lógica de redigir conquistas a partir de um caso é reaproveitada.

## Experiência do Usuário

Fluxo principal:

1. O usuário informa o link, confirma os dados lidos e avança.
2. O sistema abre a tela de edição com o currículo adaptado e a nota do ATS.
3. O usuário percorre os achados ou usa "Elucidar e melhorar" em uma experiência.
4. O sistema pergunta o que falta, redige o texto e mostra o destino sugerido.
5. O usuário edita, melhora, troca o destino se quiser e aplica.
6. O candidato clica em "Reavaliar" quando quiser, e o painel mostra a nota anterior e a nova.
7. O usuário confirma e gera o PDF.

Requisitos de UX:

- A nota e os achados ficam visíveis durante a edição, com carregamento sem bloquear o texto.
- Cada achado informa se é ajuste de redação ou lacuna real.
- O aviso de veracidade permanece visível.
- Acessibilidade: botões, perguntas e campos acessíveis por teclado e leitor de tela.

## Restrições Técnicas de Alto Nível

- Usar o provedor de IA e o ATS existentes (JOB-0048), sem novo serviço externo.
- O ATS passa a avaliar o currículo adaptado ainda não persistido, e a saída do ATS ganha destino, tipo de evidência e experiência alvo. Detalhes ficam na Tech Spec.
- Limitar a frequência de reavaliações do ATS, para controlar custo e latência. O limite será definido na Tech Spec.
- Privacidade: dados pessoais são removidos antes do envio ao provedor, como nas demais análises.
- A responsabilidade pela veracidade da resposta é do candidato. O sistema registra a origem do conteúdo.
- O fluxo não pode bloquear a geração do PDF por falha do ATS ou da IA.

## Fora de Escopo

- Formação, certificações e idiomas: são dados estáticos e ficam sem o fluxo guiado.
- Criar experiências novas pelo fluxo guiado.
- Reescrever o currículo inteiro automaticamente pela nota do ATS.
- Bloquear o PDF ou a candidatura pela nota.
- Guardar respostas "Não" para não repetir a pergunta em outras vagas.
- Validação externa das respostas do candidato.
- Mudar o formato ou o layout do PDF.
- Recalibrar os pesos do ATS (JOB-0048).

## Questões em Aberto

1. A configuração do perfil (requisito 23) vale para todo o perfil ou pode ser definida por experiência? Proposta: um valor único no perfil nesta versão.
2. O candidato pediu que "algo novo colado" vá para o perfil. Entendi como o conteúdo aprovado na edição. Se ele quis dizer texto colado livremente em qualquer campo, a regra muda e o escopo cresce. Confirmar.
3. A JOB-0048 deixa fora de escopo a alteração de interface e "reescrever o currículo pela nota do ATS". Este PRD usa a saída do ATS para guiar perguntas, não para reescrever sozinho. Confirmar que isso respeita o limite da JOB-0048.
4. Qual é o limite aceitável de latência e de reavaliações por sessão? Medir na Tech Spec.
5. Como tratar a fronteira entre conquista e responsabilidade? A heurística "mudou algo versus aplicou algo" é uma hipótese. Validar com casos reais, mantendo o destino editável.
6. Uma conquista nova gravada no perfil por uma vaga específica pode ser pouco útil em outras. Aceitar na primeira versão, com o perfil permitindo editar ou remover.
7. O fluxo de PDF salvo sem experiências estruturadas precisa de comportamento próprio? Hoje só o resumo e as tecnologias são cobertos.

## Referências

- JOB-0034 (sugestões de IA por seção), JOB-0042 (banco de conquistas), JOB-0043 (perguntas de elucidação), JOB-0045 (blocos por experiência), JOB-0048 (ATS ponderado).
