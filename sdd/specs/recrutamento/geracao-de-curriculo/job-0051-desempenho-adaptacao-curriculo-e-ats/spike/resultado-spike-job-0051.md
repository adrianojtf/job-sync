# Resultado do spike: os 55 s da análise da vaga (JOB-0051, task 3.0)

## Situação

A execução com a IA real está **PENDENTE de execução humana**. A sessão não tem `OPENAI_API_KEY` e nenhum número foi medido ou estimado.

## O que foi entregue

- `spike_analise_vaga.py`: compara quatro variantes em tempo (mediana de N execuções) e em qualidade (requisitos perdidos e acrescentados em relação à linha de base).
  - (a) linha de base, como em produção;
  - (b) esforço de raciocínio menor (`reasoning.effort=low`), válido só se o modelo aceitar o parâmetro;
  - (c) prompt de sistema enxuto;
  - (d) outro modelo (`--modelo-alternativo`), só como medição.
- Uma variante que falha (por exemplo, parâmetro não aceito) aparece como falha na tabela e não interrompe as outras.
- Sem `OPENAI_API_KEY`, o script imprime o aviso de pendência e não chama a API.
- Testes com cliente falso: `src/jobsync/tests/vaga/test_spike_analise_vaga.py`.
- Nenhuma mudança no código de produção.

## Como executar

```bash
PYTHONPATH=src python sdd/specs/recrutamento/geracao-de-curriculo/job-0051-desempenho-adaptacao-curriculo-e-ats/spike/spike_analise_vaga.py \
  files_examples/vaga-teste.txt files_examples/analise-da-aga.txt <vaga-do-usuario.txt> \
  --execucoes 3 --modelo-alternativo <id-do-modelo>
```

Cole a tabela impressa na seção abaixo.

## Tabela de tempo e qualidade

| Vaga | Variante | Mediana (s) | Requisitos | Perdidos x base | Acrescentados x base |
|---|---|---|---|---|---|
| a medir | a medir | a medir | a medir | a avaliar | a avaliar |

## Decisão

PENDENTE. Depois da medição, registre uma das opções: adotar, não adotar ou abrir task nova. Qualquer adoção em produção vira task própria; o PRD e a Tech Spec já tratam a análise como possivelmente sem correção simples.
