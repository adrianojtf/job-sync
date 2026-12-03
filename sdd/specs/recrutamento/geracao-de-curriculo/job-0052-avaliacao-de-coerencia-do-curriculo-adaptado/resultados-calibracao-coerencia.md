# Resultado da calibração da coerência (JOB-0052, task 8.0)

## Situação

**PENDENTE de execução humana.** A sessão não tinha `TYPESAFE_API_KEY` nem rede liberada para o Jev. Nenhum score, latência ou limite foi medido ou estimado.

## O que rodar

```bash
export TYPESAFE_API_KEY=...
export JOBSYNC_AVALIACAO=1
python -m pytest src/jobsync/tests/avaliacao_analises/test_medicao_coerencia_local.py -s
```

Cole aqui a tabela impressa e a sugestão de limite. Se os scores não separarem as seções a sinalizar das coerentes, revise as rubricas em `avaliador_coerencia_jev_client.py` antes de mudar `LIMITE_DE_ATENCAO`.

## Latência

Rode `spike/spike_coerencia_jev.py` (ver `spike/resultado-spike-job-0052.md`) e registre o p95 contra a meta de 15 s.
