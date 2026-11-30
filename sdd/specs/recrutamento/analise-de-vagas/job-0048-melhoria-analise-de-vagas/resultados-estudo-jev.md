# Estudo de viabilidade do Jev — JOB-0048

## O que foi verificado

- O SDK 0.6.0 da TypeSafe aceita perguntas Choice, Score e Noul. Os campos de resposta são `answers`, `scores`, `choices` e `nouls`. Verificado na leitura do SDK.
- `ClienteJev` cobre os três tipos (`avaliar`, `avaliar_scores`, `avaliar_escolhas`, `avaliar_nouls`) com fábricas injetáveis para teste.
- Usos implementados com o Jev: detecção de idioma, classificação de importância de requisitos, avaliação de evidência no currículo e análise do anúncio (seis perguntas Score e três Noul).
- Cada uso tem teste unitário com fake do cliente. A falha do Jev não bloqueia o fluxo: a evidência fica incerta e a análise do anúncio devolve erro 502 tratado.

## O que não foi medido

- Custo, latência e consistência reais do Jev: exigem chave e não havia acesso nesta sessão. Nenhum número é afirmado aqui.
- Concordância entre importância extraída e gabarito: depende do Jev e das vagas carregadas.
- Política de retenção de dados da TypeSafe e da OpenAI: não verificada. Por isso o texto do currículo é anonimizado antes do envio ao Jev.

## Conclusão provisória (inferência, não medida)

O Jev é viável para as perguntas de classificação e pontuação, pelo desenho do SDK e pelo custo declarado pelo autor ("mais barato e rápido"). A decisão final depende da medição com chaves reais, descrita em `resultados-medicao-2026-11-30.md`.
