# Tarefa 5.0: Paralelizar a adaptação do currículo em ondas

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

`AdaptarCurriculoParaVaga` passa a gerar seções de texto e experiências ao mesmo tempo, respeitando as dependências medidas. Caminho crítico estimado: ~71 s sem cache e ~16 s com a análise em cache (projeção).

<requirements>
- Recebe `ExecutorDeTarefas` por construtor; o padrão é `ExecutorSequencial`, e os testes existentes passam sem edição.
- Onda 1 (paralela): avaliar descrição da vaga, extrair currículo (só PDF) e analisar vaga. Onda 2: identificar equivalências. Onda 3 (paralela): todas as seções de texto e todas as experiências; `selecionar_competencias` roda antes dela. Onda 4 (paralela): avaliação Jev das experiências.
- Rascunho final com a mesma ordem de seções e de experiências de hoje.
- Falha de avaliação Jev continua virando `INDISPONIVEL` por tarefa; falha na geração de seção ou experiência interrompe com o mesmo erro de hoje.
- Só PERFIL e TECNOLOGIAS usam as equivalências do plano; as demais seções não dependem do plano.
- A composição (`dependencies.py`) injeta o executor em threads; o serviço não importa threads nem outro Service.
- Mantém as etapas de medição existentes.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [ ] 5.1 Testes vermelhos: saída idêntica com o executor sequencial; com barreira, seções e experiências rodam juntas; ordem preservada; falha de experiência propaga o mesmo erro; falha de avaliação vira `INDISPONIVEL`; extração só no fluxo de PDF.
- [ ] 5.2 Implementar as ondas no serviço (green).
- [ ] 5.3 Injetar o executor em threads em `dependencies.py`; refatorar e rodar a suíte de `curriculo` e a de API.

## Detalhes de Implementação

Techspec: "Arquitetura do Sistema > Fluxo de dados da adaptação", "Interfaces Principais" (esboço da onda 3) e "Decisões Principais" (avaliações em onda própria). PRD: RF5 a RF9.

Complexidade: high. Dependências: 4.0.

## Critérios de Sucesso

- Com o executor sequencial, todos os testes existentes do serviço passam sem edição.
- Com o executor em threads, os tempos das etapas se sobrepõem nos logs `jobsync.medicao`.
- Nenhuma regressão em relação à linha de base.

## Testes da Tarefa

- [ ] Testes de `AdaptarCurriculoParaVaga` (sequencial e em paralelo).
- [ ] Regressão: `tests/curriculo` e `tests/entrypoints/api`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`
- `src/jobsync/entrypoints/api/dependencies.py`
- `src/jobsync/tests/curriculo/test_adaptar_curriculo_para_vaga_service.py`
