# Documento de Requisitos de Produto (PRD)

- **Código**: `JOB-0050`
- **Módulo**: `recrutamento`
- **Subsistema**: `geracao-de-curriculo`
- **Resumo da funcionalidade**: `adicao-rapida-de-skill-do-ats`
- **Status**: Rascunho

## Visão Geral

Na edição guiada por ATS (JOB-0049), cada ponto apontado pelo ATS tem o botão "Elucidar e melhorar". Ele pergunta o que falta, redige o texto e aplica. Serve quando o candidato precisa descrever como usou algo. Quando ele já sabe que usou a tecnologia e só falta constar no currículo, o caminho é longo: diálogo, perguntas, redação, aplicação.

Este PRD adiciona um **atalho**: um botão "+" ao lado de cada ponto do ATS que é uma skill (AWS, Kafka, Redis). O "+" abre um modal em que o candidato marca as experiências em que usou a tecnologia. O sistema coloca a skill nas tecnologias gerais e em cada experiência marcada, e propõe encaixar a tecnologia em uma responsabilidade já existente da experiência. O candidato vê o antes e o depois e aprova cada proposta.

Analogia: o "Elucidar e melhorar" é uma entrevista, e o "+" é um carimbo. O carimbo é rápido, e por isso pede uma confirmação explícita de que o fato é verdadeiro.

Depende da JOB-0049 (achados do ATS, painel, aplicação no formulário e gravação no perfil) e da JOB-0048 (distinção entre ajuste de redação e lacuna real).

## Objetivos

- O candidato adiciona uma skill apontada pelo ATS em poucos cliques, sem responder a perguntas.
- A skill entra nas tecnologias gerais e nas experiências escolhidas.
- Quando houver uma responsabilidade existente em que a tecnologia caiba, o candidato a vê reescrita e aprova.
- Nenhuma afirmação nova entra no currículo sem que o candidato a confirme.
- A tela avisa que a nota do ATS ficou desatualizada, e o candidato a reavalia quando quiser.

Como medir o sucesso (metas a confirmar na Tech Spec):

- Em avaliação manual com ao menos duas vagas e um perfil com lacunas, adicionar uma skill leva no máximo quatro ações do candidato (abrir, marcar, confirmar, aplicar).
- Nenhuma responsabilidade reescrita traz número, resultado ou tecnologia além da que o candidato escolheu adicionar.
- Em 100% dos pontos de "lacuna real", o botão exige a confirmação explícita e nenhuma experiência vem marcada.
- Nenhuma regressão nos testes da JOB-0049.

## Histórias de Usuário

Persona principal: **candidato** que vê no painel do ATS uma tecnologia que usou e que não consta no currículo.

1. Como candidato, quero um botão "+" ao lado de cada skill apontada pelo ATS, para adicioná-la sem passar por perguntas.
2. Como candidato, quero escolher em quais experiências usei a tecnologia, para ela entrar só onde é verdade.
3. Como candidato, quero ver a responsabilidade atual e a versão proposta lado a lado, para aprovar ou recusar cada reescrita.
4. Como candidato, quero que a adição funcione mesmo sem reescrever nada, para só constar a skill quando não houver onde encaixar.
5. Como candidato, quero confirmar explicitamente que usei uma tecnologia que o ATS marcou como lacuna real, para nada entrar no currículo por engano.
6. Como candidato, quero ver a nota do ATS atualizar depois da adição, para saber o efeito dela.
7. Como candidato, quero que a skill também seja gravada no meu perfil quando essa opção estiver ligada, para não repetir a adição em outra vaga.

Casos extremos:

- A skill já existe na experiência marcada: ela não se repete, e a proposta de responsabilidade continua possível.
- Nenhuma responsabilidade comporta a tecnologia: entra só a skill, e o modal informa isso.
- O candidato recusa todas as reescritas: entra só a skill.
- O candidato não marca nenhuma experiência: a skill entra só nas tecnologias gerais.
- O ponto do ATS não tem experiência apontada: nenhuma vem marcada.
- A IA indisponível: a skill entra mesmo assim, sem proposta de reescrita, e o modal avisa.
- Experiência sem nenhuma responsabilidade: entra só a skill.

## Funcionalidades Principais

### 1. Botão "+" no painel do ATS

Requisitos funcionais:

1. Cada ponto do ATS cujo destino é skill deve ter um botão "+" com nome acessível "Adicionar [skill] ao currículo".
2. Pontos de destino skill ou responsabilidade têm o "+". Pontos de destino conquista ou contexto não têm: a conquista pede um resultado que só o candidato conhece e o contexto é um parágrafo único, e ambos ficam no "Elucidar e melhorar". *Escopo ampliado depois da primeira versão, que só previa o "+" para skill.*
3. O botão abre o modal de adição daquela skill.

### 2. Modal de adição

Requisitos funcionais:

4. O modal lista as experiências do currículo em edição, cada uma com uma caixa de marcação.
5. Para ponto de ajuste de redação, a experiência apontada pelo ATS vem marcada, e o candidato pode desmarcá-la.
6. Para ponto de lacuna real, nenhuma experiência vem marcada, e o modal mostra a confirmação "Confirmo que usei [skill] nas experiências selecionadas". Sem a confirmação marcada, o modal não aplica nada.
7. O candidato pode aplicar sem marcar nenhuma experiência; a skill entra só nas tecnologias gerais.

### 3. Proposta de reescrita

Requisitos funcionais:

8. Para cada experiência marcada, o sistema deve procurar uma responsabilidade existente em que a tecnologia caiba e propor a reescrita dela.
9. A reescrita só pode acrescentar a tecnologia escolhida. Ela não pode acrescentar número, resultado, cliente, prazo ou outra tecnologia.
10. O modal mostra, por experiência, a responsabilidade atual e a versão proposta lado a lado, com uma opção de aceitar ou recusar.
11. A recusa de uma proposta não impede a adição da skill nessa experiência.
12. Quando nenhuma responsabilidade comportar a tecnologia, o modal informa e a skill entra sem reescrita.
13. A proposta não cria responsabilidade nova.

### 4. Aplicação

Requisitos funcionais:

14. Ao aplicar, a skill entra nas tecnologias gerais e em cada experiência marcada, sem repetir uma já existente.
15. Cada reescrita aceita substitui a responsabilidade original no formulário.
16. O que foi aplicado entra como edição ainda não salva, como qualquer outra alteração da tela.
17. Com a gravação no perfil ligada (JOB-0049), a skill e as reescritas aceitas também são gravadas na experiência correspondente do perfil.
18. Depois de aplicar, o painel avisa que a nota está desatualizada. O ATS só é reavaliado quando o candidato clica em "Reavaliar", e então a variação da nota aparece no painel.

### 5. Adição de responsabilidade

Para os pontos de destino responsabilidade (por exemplo "desenvolvimento de APIs" ou "documentação técnica"), o "+" abre um modal mais curto, sem reescrita por IA: a responsabilidade nova é um texto do próprio candidato.

Requisitos funcionais:

19. O modal lista as experiências com caixas de marcação, com a mesma regra de marcação e de confirmação da skill: em ajuste de redação a experiência apontada vem marcada; em lacuna real nenhuma vem marcada e a confirmação "Confirmo que fiz [responsabilidade] nas experiências selecionadas" é obrigatória.
20. O modal traz um campo de texto já preenchido com o requisito do ATS escrito como frase, para o candidato editar. O texto não passa pela IA.
21. Ao aplicar, o texto entra como uma nova responsabilidade em cada experiência marcada, sem repetir uma já existente (a comparação ignora caixa, acento e pontuação).
22. Só é possível aplicar com ao menos uma experiência marcada, texto não vazio e, na lacuna real, a confirmação marcada.
23. Com a gravação no perfil ligada, a responsabilidade também é gravada na experiência correspondente do perfil. O painel avisa que a nota está desatualizada, como na skill.

## Experiência do Usuário

Fluxo principal:

1. No painel do ATS, o candidato vê "Redis · Lacuna real · Skill" com o botão "+".
2. Ele clica no "+" e o modal abre com as experiências desmarcadas e a confirmação.
3. Ele marca duas experiências e a confirmação.
4. O sistema mostra, para cada uma, a responsabilidade atual e a proposta.
5. O candidato aceita uma e recusa a outra.
6. Ele aplica, e o painel avisa que a nota está desatualizada até ele clicar em "Reavaliar".

Requisitos de UX:

- O modal informa quantas experiências foram marcadas e quantas reescritas serão aplicadas.
- O aviso de veracidade da revisão permanece visível.
- Acessibilidade: o "+", as caixas de marcação, a confirmação e as propostas são acessíveis por teclado e leitor de tela, com o foco devolvido ao "+" ao fechar.

## Restrições Técnicas de Alto Nível

- Usar o provedor de IA existente, sem novo serviço externo.
- A proposta de reescrita é uma etapa de IA; a adição da skill não pode depender dela.
- A garantia contra número ou fato inventado deve ser verificada em código, como na JOB-0049, e não só no prompt.
- Privacidade: o texto das experiências segue anonimizado antes de ir ao provedor de IA.
- Reaproveitar a regra de aplicação, a gravação no perfil e a reavaliação do ATS da JOB-0049, sem duplicá-las.

## Fora de Escopo

- Botão "+" para pontos de destino conquista ou contexto.
- Criar uma responsabilidade nova para encaixar a tecnologia.
- Adicionar várias skills de uma vez.
- Escolher o destino da skill (ela entra sempre em skills e nas tecnologias gerais).
- Reescrever conquistas ou contexto da experiência.
- Mudar a nota ou os pesos do ATS (JOB-0048).

## Questões em Aberto

1. Como o sistema decide que uma responsabilidade "comporta" a tecnologia? A proposta é deixar a IA escolher e mostrar sempre o antes e o depois para o candidato conferir. Validar com casos reais.
2. Quantas responsabilidades por experiência entram na proposta? Proposta inicial: no máximo uma por experiência marcada.
3. O "+" também deve ser oferecido no painel do ATS fora da edição guiada, por exemplo na análise avulsa? Proposta: não nesta versão.
4. Qual é a latência aceitável para a proposta de reescrita com várias experiências marcadas? Medir na Tech Spec.

## Referências

- JOB-0049 (edição guiada por ATS), JOB-0048 (ATS ponderado).
