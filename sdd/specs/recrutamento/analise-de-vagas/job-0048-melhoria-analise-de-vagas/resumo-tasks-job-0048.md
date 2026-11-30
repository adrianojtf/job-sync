# Resumo de Tarefas de Implementação — JOB-0048

## Visão Geral

Melhorar a análise de vagas: importância e profundidade dos requisitos, ATS ponderado com evidência, idioma padrão do currículo, base de medição e geração do currículo com a análise nova. Documentos: `prd-job-0048.md` e as Tech Specs A a E.

## Tarefas

- [x] 1.0 Base de medição e linha de base
- [x] 2.0 ClienteJev com Choice e Noul
- [x] 3.0 Idioma padrão do currículo
- [x] 4.0 Modelo e extração de requisitos
- [x] 5.0 Análise guardada na vaga
- [x] 6.0 Casamento léxico e catálogo
- [x] 7.0 Anos e nota do ATS
- [x] 8.0 Evidência por significado e anonimização
- [x] 9.0 Análise do anúncio, medição final e estudo do Jev
- [x] 10.0 Geração do currículo com a análise nova
- [x] 11.0 Métrica de falso positivo por grupo
- [x] 12.0 Catálogo de equivalências na seleção de competências
- [x] 13.0 Anonimização dos adaptadores de geração
- [x] 14.0 Sugestões de ATS separadas em redação e lacunas

## Detalhamento

| # | Título | Spec | Complexidade | Dependências | Testes principais |
|---|---|---|---|---|---|
| 1.0 | Base de medição e linha de base | C | medium | — | Métricas com gabaritos sintéticos; relatório sem texto de vaga |
| 2.0 | ClienteJev com Choice e Noul | A | medium | — | Respostas fakes do SDK; mapeamento; erros |
| 3.0 | Idioma padrão do currículo | D | medium | 2.0 | Detector com cliente fake; rota; hook com atraso e sem sobrescrever escolha manual |
| 4.0 | Modelo e extração de requisitos | A | high | 2.0 | Tabela de casos por regra; parser com respostas antigas e novas; fallback sem Jev |
| 5.0 | Análise guardada na vaga | A | medium | 4.0 | Ida e volta do serializador; rotas; perfil alheio; dados antigos |
| 6.0 | Casamento léxico e catálogo | B | high | 4.0 | Um teste por falha dos gabaritos |
| 7.0 | Anos e nota do ATS | B | high | 6.0 | Formatos de periodo; faixas e barreira; teste metamórfico |
| 8.0 | Evidência por significado e anonimização | B | high | 2.0, 7.0 | Nenhum dado pessoal no envio; faixas do Noul; falha do Jev |
| 9.0 | Análise do anúncio, medição final e estudo do Jev | C | high | 1.0, 5.0, 8.0 | Cinco perguntas novas; relatório antes e depois |
| 10.0 | Geração do currículo com a análise nova | E | high | 9.0 | Prompts sem dados pessoais; regressão da geração |
| 11.0 | Métrica de falso positivo por grupo | F | low | 1.0 | Grupo coberto fora dos falsos positivos |
| 12.0 | Catálogo na seleção de competências | F | medium | 6.0, 10.0 | Equivalência do catálogo; regressão |
| 13.0 | Anonimização dos adaptadores de geração | F | high | 10.0 | Prompts sem dados pessoais; saída sem marcador |
| 14.0 | Sugestões de ATS separadas | F | medium | 10.0 | Resposta nova e antiga; contrato aditivo |

## Dependências e questões em aberto

- Ordem de execução: 1.0 e 2.0, 3.0, 4.0, 5.0 e 6.0, 7.0, 8.0, 9.0, 10.0.
- As vagas da base precisam estar carregadas no sistema do autor para a medição completa (tasks 1.0 e 9.0).
- Chaves `OPENAI_API_KEY` e `TYPESAFE_API_KEY` para medições reais; os testes usam fakes.
- Valores iniciais de nota, faixas e pesos são calibrados na task 9.0.
- Exceção: a extração do PDF envia nome e contato ao GPT (spec B, questão em aberto).

## Arquivos de origem

- PRD: `prd-job-0048.md`
- Tech Spec F: `techspec-job-0048-f-pendencias-geracao.md`
- Tech Spec A: `techspec-job-0048-a-modelo-extracao.md`
- Tech Spec B: `techspec-job-0048-b-ats-ponderado.md`
- Tech Spec C: `techspec-job-0048-c-anuncio-viabilidade-base.md`
- Tech Spec D: `techspec-job-0048-d-idioma-padrao.md`
- Tech Spec E: `techspec-job-0048-e-geracao-curriculo.md`
