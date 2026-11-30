# Medição determinística — 2026-11-30 (JOB-0048, task 9.0)

## Escopo e limites

- Mede casamento, anos de experiência e nota nova sobre o currículo-base, usando os requisitos e as importâncias do gabarito (anotação do autor ou delegada).
- Não usa GPT nem Jev: requisitos descritivos ficam incertos (teto 84) e a concordância de importância não é medida.
- O texto do currículo-base é uma reconstrução a partir do currículo anexado pelo autor (arquivo fora do repositório), e não o PDF original. Valores podem diferir ligeiramente da medição real.
- A nota atual vem do gabarito (linha de base registrada na task 1.0).

## Resultado

| Caso | Anotação | Nota atual | Nota nova | Variação | Falsos positivos | Falsos negativos |
|---|---|---|---|---|---|---|
| 001 | aceita_pelo_autor | 40 | 50 | +10 | 0 | 2 |
| 002 | independente | 17 | 20 | +3 | 1 | 1 |
| 003 | delegada | 32 | 41 | +9 | 4 | 0 |
| 004 | independente | 22 | 49 | +27 | 0 | 3 |
| 005 | parcial | 38 | 92 | +54 | 0 | 0 |
| 006 | independente | 33 | 55 | +22 | 0 | 0 |
| 007 | independente | 27 | 59 | +32 | 2 | 1 |
| 008 | parcial | 18 | 35 | +17 | 1 | 0 |

## Análise dos erros de casamento

- Todos os falsos positivos (ECS, FastAPI, NestJS, Oracle, Kubernetes, Kafka, C#) pertencem a um grupo de alternativas. O requisito é marcado como coberto por equivalente do grupo (por exemplo, Docker cobre containers; RabbitMQ cobre mensageria). Esse é o comportamento previsto na spec B. A métrica atual conta o caso como falso positivo, pois o gabarito registra a situação literal do termo. Este é um limite da métrica, não do casamento.
- Falsos negativos restantes são requisitos descritivos (observabilidade, monitoramento, domínio financeiro, FinTech, alto volume transacional, track record). Dependem da avaliação de evidência por Jev, que não rodou nesta medição.
- Nenhum limiar, peso ou item de catálogo foi alterado com base nesta medição. Os valores iniciais seguem como definidos nas specs.

## Atualização (task 11.0)

A métrica passou a separar cobertura por grupo de falso positivo. Com ela, os falsos positivos caíram a zero nos oito casos. Os requisitos cobertos por equivalente do grupo aparecem em `cobertos_por_grupo`: ECS (002); FastAPI, NestJS, Oracle e Kubernetes (003); Kafka e Kubernetes (007); C# (008). Os falsos negativos não mudaram.

## Pendente

- Repetir a medição com o PDF original, as oito vagas carregadas no sistema do autor e chaves do Jev e do GPT, para medir concordância de importância, consistência entre execuções e falsos negativos descritivos.
