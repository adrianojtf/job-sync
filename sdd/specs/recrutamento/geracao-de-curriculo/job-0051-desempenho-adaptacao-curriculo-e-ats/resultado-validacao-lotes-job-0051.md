# Resultado da validação dos lotes de sugestões de ATS (JOB-0051, task 8.0)

## O que foi entregue e testado

- `GerarSugestoesAtsClient` divide os requisitos faltantes em lotes de até 7 quando são mais de 8.
- Alternativas do mesmo grupo ficam no mesmo lote. Um grupo maior que o lote vira um lote próprio.
- Os lotes rodam em paralelo pelo `ExecutorDeTarefas` de processo e o resultado é reunido na ordem original, com cada requisito uma vez.
- `ATS_SUGESTOES_TAMANHO_LOTE=0` volta a uma única chamada. `ATS_SUGESTOES_LIMIAR_LOTES` define o limiar (padrão 8).
- Cada lote registra `etapa=gerar_sugestoes_ats lote=i/n requisitos=k` no logger `jobsync.medicao`, sem texto da vaga nem do currículo.
- Testes com cliente falso: `tests/curriculo/test_gerar_sugestoes_ats_client_em_lotes.py`.

## Validação lado a lado com a IA real

Status: **PENDENTE de execução humana.** Exige `OPENAI_API_KEY` real. Nenhum número foi medido nem estimado aqui.

Como executar:

1. Escolha uma vaga com 15 a 25 requisitos faltantes e um currículo real.
2. Rode a análise ATS com `ATS_SUGESTOES_TAMANHO_LOTE=0` e depois com `ATS_SUGESTOES_TAMANHO_LOTE=7`, com a mesma entrada.
3. Compare, nas duas execuções:
   - cada requisito faltante aparece uma vez entre ajustes, lacunas e achados;
   - a classificação (ajuste de redação ou lacuna real) é parecida;
   - nenhuma sugestão afirma experiência que o candidato não tem;
   - `duracao_ms` de `etapa=gerar_sugestoes_ats` (soma dos lotes contra o maior lote) e de `etapa=analisar_ats_vaga`.

| Requisitos faltantes | Tempo sem lotes (s) | Tempo com lotes (s) | Diferença de qualidade observada |
|---|---|---|---|
| a medir | a medir | a medir | a avaliar |

Projeção do PRD (hipótese a confirmar): de cerca de 24 s para 8 a 10 s com 21 requisitos.
