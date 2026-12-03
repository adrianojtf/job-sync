# Medição das análises de vaga (JOB-0048)

Mede a análise atual (extração de requisitos e ATS) sobre as vagas da base de referência e compara com os gabaritos anotados à mão.

## O que fica no repositório

- `gabaritos/caso-001.json` a `caso-008.json`: decisão final do autor por requisito, nota atual medida e status da anotação (`independente`, `parcial`, `aceita_pelo_autor`, `delegada`). Só os casos independentes entram na concordância de importância.
- Nenhum texto de vaga nem de currículo.

## O que fica fora do repositório

- As vagas ficam no sistema, na tabela `vaga`, com a descrição. O usuário as exclui manualmente.
- `mapa-local.json` (ignorado pelo Git): para cada caso, o `id` da vaga e o caminho do currículo-base em texto. Modelo em `mapa-local.exemplo.json`.

## Como medir

```bash
export DATABASE_URL=postgresql://usuario:senha@localhost:5432/job_sync
export OPENAI_API_KEY=...
export JOBSYNC_AVALIACAO=1
export JOBSYNC_EXECUCOES=3
python -m pytest src/jobsync/tests/avaliacao_analises/test_medicao_local.py -s
```

Sem `JOBSYNC_AVALIACAO` ou sem `mapa-local.json`, a medição se pula. O relatório sai no terminal; salve-o como `resultados-medicao-<data>.md` na pasta da spec.

## Linha de base (notas atuais, medidas à mão em 2026-11-30)

001: 40, 002: 17, 003: 32, 004: 22, 005: 38, 006: 33, 007: 27, 008: 18.

## Calibração da avaliação de coerência (JOB-0052)

- `gabaritos_coerencia/caso-c01` a `c03`: rascunho fiel, experiência inventada e contradição de anos. Os textos são fictícios. Cada seção traz o esperado: `ok` ou `sinalizar`.
- `medicao_coerencia.py` mede o score de cada seção e verifica se uma linha separa as seções a sinalizar das coerentes. O relatório guarda só scores e rótulos.
- Os testes `test_gabarito_coerencia.py` e `test_medicao_coerencia.py` rodam sempre, com dublê do avaliador.
- A medição com o Jev real precisa de chave e de rede, então ela se pula sem as duas variáveis:

```bash
export TYPESAFE_API_KEY=...
export JOBSYNC_AVALIACAO=1
python -m pytest src/jobsync/tests/avaliacao_analises/test_medicao_coerencia_local.py -s
```

- A medição passa o perfil inteiro como base de cada experiência. Em produção, a base da experiência é só a experiência casada do perfil. Por isso o resultado serve de guia: confirme o limite com rascunhos reais antes de alterar `LIMITE_DE_ATENCAO` e `CONFIANCA_MINIMA`.
- Salve o relatório como `resultados-calibracao-coerencia-<data>.md` na pasta da spec.
