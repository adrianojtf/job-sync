# Documento de Requisitos de Produto (PRD)

- **Código**: `JOB-0051` (premissa: sequência após a JOB-0050; confirmar o código real no Jira)
- **Módulo**: `recrutamento`
- **Subsistema**: `geracao-de-curriculo`
- **Resumo da funcionalidade**: `desempenho-adaptacao-curriculo-e-ats`
- **Status**: Rascunho

## Visão Geral

Adaptar o currículo a uma vaga e avaliar o ATS demoram demais. Numa medição real (perfil com 6 experiências, vaga em inglês), o candidato esperou cerca de **204 segundos** entre os dois passos: 120 s para o rascunho adaptado e 84 s para a análise ATS.

As medições (PR 83, logger `jobsync.medicao`) mostram onde o tempo vai:

| Etapa | Adaptação | ATS |
|---|---|---|
| Análise da vaga (1 chamada OpenAI) | 55,5 s | 59,0 s |
| Ajuste das 6 experiências, em série | 44,4 s | |
| Ajuste das 4 seções de texto, em série | 15,0 s | |
| Geração de sugestões (OpenAI) | | 24,1 s |
| Equivalências de tecnologia | 3,6 s | |
| Jev (avaliações e evidências) | 1,6 s | 1,1 s |

Dois fatos pesam mais que os outros. Primeiro, a **mesma vaga é analisada duas vezes** (114,5 s dos 204 s, ou 56%). Segundo, o trabalho que não depende de outro roda **em fila**, como um caixa único atendendo clientes que poderiam ser atendidos em guichês paralelos.

Este PRD reduz essa espera sem mudar o que o candidato recebe.

## Objetivos

- Encurtar a espera pela adaptação do currículo e pela análise ATS.
- Nunca pagar duas vezes pela análise da mesma vaga.
- Manter o resultado equivalente ao atual, em conteúdo e em segurança dos dados.
- Tornar o tempo de cada etapa visível, para guiar as próximas melhorias.

Metas (premissas a confirmar; o ponto de partida é a medição acima):

| Indicador | Hoje | Meta |
|---|---|---|
| Adaptação, com a análise da vaga já pronta | 120 s | até 30 s |
| Adaptação, primeira vez numa vaga nova | 120 s | até 75 s |
| Análise ATS, com a análise da vaga já pronta | 84 s | até 25 s |
| Análise ATS, com sugestões em lotes (fase final) | 84 s | até 12 s |
| Repetição da análise de uma mesma vaga | 55 a 59 s por vez | 0 s (reaproveitada) |

Metas de tempo são projeções a partir das medições, não garantias. A Tech Spec define como cada fase será medida.

## Histórias de Usuário

Persona principal: **candidato** que cola ou captura uma vaga e quer o currículo adaptado e a nota ATS.

1. Como candidato, quero receber o rascunho adaptado em bem menos tempo, para não abandonar a tela achando que travou.
2. Como candidato, quero que reavaliar o ATS depois de editar o rascunho seja rápido, para ajustar o texto em ciclos curtos.
3. Como candidato, quero que o sistema não repita o trabalho sobre a mesma vaga, para eu não esperar duas vezes pelo mesmo resultado.
4. Como pessoa que mantém o sistema, quero ver quanto cada etapa demora, para saber onde investir a próxima melhoria.
5. Caso extremo: como candidato, quero que, se uma etapa de IA falhar ou estiver lenta, o sistema continue se comportando como hoje (aviso de indisponibilidade, sem perder o restante).

## Funcionalidades Principais

**F1. Reaproveitar a análise da vaga.** A análise de uma descrição já feita volta na hora, quando o texto é o mesmo, durante um período limitado.

- RF1. A análise de uma mesma descrição de vaga é feita uma única vez dentro do período de validade, seja na adaptação, no ATS ou em reavaliações.
- RF2. Se duas solicitações da mesma vaga chegarem juntas, a segunda espera a primeira em vez de refazer a análise.
- RF3. Uma análise que falhou nunca é reaproveitada.
- RF4. O período de validade e o limite de vagas guardadas são configuráveis.

**F2. Adaptar o currículo em paralelo.** As partes independentes da adaptação (seções e experiências) são geradas ao mesmo tempo.

- RF5. A adaptação gera as experiências e as seções de texto simultaneamente, respeitando as dependências entre elas.
- RF6. O rascunho final mantém a mesma ordem de seções e de experiências de hoje.
- RF7. O número de chamadas de IA simultâneas tem um teto configurável, para respeitar limites de taxa do provedor.
- RF8. Falha de uma avaliação automática continua marcada como indisponível, sem derrubar o rascunho, como hoje.
- RF9. Falha na geração de uma experiência ou seção continua interrompendo a adaptação com o mesmo erro de hoje.

**F3. Preparar a análise da vaga antes do clique.** Enquanto o candidato revisa a vaga, o sistema já analisa a descrição.

- RF10. Ao carregar a vaga na tela de ajuste, o sistema inicia a análise em segundo plano, sem bloquear a tela.
- RF11. Falha ou lentidão desse preparo não aparece ao candidato; a adaptação segue o fluxo normal.
- RF12. O preparo respeita limite de uso por pessoa, para não gerar custo indevido.

**F4. Sugestões de ATS em lotes paralelos.** Hoje uma única chamada de IA gera as sugestões de todos os requisitos faltantes (24 s para 21 requisitos). A funcionalidade divide esses requisitos em grupos pequenos, gera cada grupo ao mesmo tempo e reúne as respostas. Cada requisito já é tratado de forma independente no prompt atual, então o resultado reunido tem o mesmo formato. A fase final só vai a produção depois de uma comparação lado a lado com o resultado atual.

- RF13. Quando há mais de 8 requisitos faltantes, as sugestões são geradas em lotes simultâneos de até 7 requisitos e reunidas em uma só resposta. Com 8 ou menos, continua uma única chamada.
- RF14. O resultado reunido tem o mesmo formato de hoje: ajustes de redação, lacunas e achados, com cada requisito faltante aparecendo exatamente uma vez.
- RF15. O tamanho do lote é configurável; o valor "sem lotes" restaura o comportamento atual.

**F5. Investigar a lentidão da própria análise da vaga.** A chamada isolada leva 55 a 59 s, e a causa é desconhecida.

- RF16. Uma investigação com prazo definido compara alternativas (por exemplo esforço de raciocínio, tamanho do prompt e da saída, outro modelo) e registra o tempo e a qualidade de cada uma.
- RF17. Qualquer alternativa adotada só entra com a mesma qualidade de requisitos extraídos que a atual, comprovada por comparação em vagas reais.

**F6. Observabilidade.**

- RF18. Cada etapa continua registrando sua duração (`jobsync.medicao`), agora também indicando se a análise da vaga veio do cache.
- RF19. Nenhum registro contém texto do currículo, da vaga ou mensagem de erro.

## Experiência do Usuário

- O fluxo e as telas não mudam. O candidato percebe só que o rascunho e o ATS chegam mais rápido.
- Quando a análise já foi preparada, a adaptação deve parecer quase imediata.
- Se a espera continuar longa em algum caso, a tela mantém o indicador de carregamento atual. Um indicador de progresso por etapa fica fora deste PRD.
- Acessibilidade: nenhuma mudança visual; o estado de carregamento atual continua anunciado como hoje.

## Restrições Técnicas de Alto Nível

- Integrações externas: OpenAI (Responses API) e Jev (TypeSafe), que já estão em uso. Ambas têm limites de taxa que não conheço; a concorrência precisa de teto.
- O limite do proxy (nginx) é de 180 s. Hoje a adaptação usa 120 s; nenhuma mudança pode aproximá-la desse limite.
- Privacidade: texto de vaga e currículo não entram em logs; chaves de cache não expõem o texto.
- Hoje o serviço roda em um único processo. Cache e limites valem por processo.
- Validade do cache da análise da vaga: 20 minutos. Teto de 6 chamadas de IA simultâneas por processo.
- A arquitetura hexagonal e as regras de dependência entre domínios do projeto continuam valendo.

## Fora de Escopo

- Trocar de provedor ou de modelo como decisão fechada (só como resultado da investigação F5).
- Cache compartilhado entre processos (Redis ou banco).
- Indicador de progresso por etapa na tela.
- Tornar a adaptação ou o ATS assíncronos com consulta posterior (polling ou envio por eventos).
- Mover as avaliações Jev para chamadas separadas: elas somam menos de 2 s.
- Otimizar as chamadas ao Jev do ATS: 33 consultas levam cerca de 1 s e já rodam em paralelo.
- Mudanças em prompts que alterem o conteúdo gerado.

## Questões em Aberto

Decididas nesta revisão: validade do cache em **20 minutos**; teto de **6 chamadas simultâneas**; sugestões em lotes aprovadas como fase final (F4, regras em RF13 a RF15).

Ainda pendentes, com a premissa adotada:

1. Código Jira real (premissa: `JOB-0051`).
2. As metas de tempo da tabela estão certas, ou o negócio exige outras?
3. Limite de vagas guardadas no cache (premissa: 128).
4. Qual é o limite de taxa contratado na OpenAI e no Jev? O teto de 6 chamadas foi aceito sem conhecê-lo.
5. Há plano de rodar vários processos? Se sim, o cache compartilhado passa a ser requisito.
6. A primeira adaptação de uma vaga nova em até 75 s é aceitável, ou depende do resultado de F5 para ficar menor?
