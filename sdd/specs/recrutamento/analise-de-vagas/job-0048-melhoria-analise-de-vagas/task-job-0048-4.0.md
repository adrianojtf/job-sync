# Tarefa 4.0: Modelo e extração de requisitos

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-a-modelo-extracao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Ampliar o `RequisitoTecnico` e a extração, com a decisão de importância feita por regras puras e pelo Jev quando o anúncio não declara seções.

<requirements>
- Campos novos com valores padrão: importância, profundidade, anos, versão, grupo, trecho, barreira e descritivo.
- `LimpadorDeTextoDeVaga` e `DefinirImportanciaDoRequisito` como Domain Services puros.
- Prompt e parser do GPT estendidos, aceitando respostas antigas.
- Classificador de importância pelo Jev, com fallback para esperado e incerto.
</requirements>

## Subtarefas

- [ ] 4.1 Estender enums, VO `VersaoExigida` e `RequisitoTecnico`/`AnaliseVaga`.
- [ ] 4.2 Implementar `LimpadorDeTextoDeVaga`.
- [ ] 4.3 Implementar `DefinirImportanciaDoRequisito` (regras da spec A).
- [ ] 4.4 Implementar porta e adaptador do classificador pelo Jev.
- [ ] 4.5 Estender prompt e parser do `JobDescriptionAnalyzerClient`.

## Detalhes de Implementação

Seguir `techspec-job-0048-a-modelo-extracao.md` (Tech Spec A). Dependências: 2.0. Complexidade: high.

## Critérios de Sucesso

- Os casos 001 a 008 viram testes das regras.
- Respostas antigas continuam sendo lidas.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários de cada Domain Service, do parser e do classificador.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/vaga/domain/analise_vaga.py`
- `src/jobsync/vaga/adapters/job_description_analyzer_client.py`
