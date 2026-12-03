# Tarefa 8.0: Sugestões de ATS em lotes paralelos

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

`GerarSugestoesAtsClient` divide os requisitos faltantes em lotes de 7 quando são mais de 8, gera os lotes juntos e reúne as respostas. Projeção: de ~24 s para ~8 a 10 s com 21 requisitos (hipótese a confirmar).

<requirements>
- Com 8 requisitos ou menos, uma única chamada, como hoje (`ATS_SUGESTOES_LIMIAR_LOTES`=8); acima disso, lotes de `ATS_SUGESTOES_TAMANHO_LOTE`=7 (0 desliga os lotes).
- Requisitos do mesmo grupo de alternativas (ex.: "Terraform ou CloudFormation") ficam no mesmo lote.
- Executa os lotes com `ExecutorDeTarefas`; reúne ajustes, lacunas e achados na ordem original.
- Cada requisito faltante aparece exatamente uma vez no resultado reunido; a falha de um lote falha o conjunto com o mesmo erro de hoje.
- Cada lote reenvia currículo e vaga; a regra de anonimização do prompt continua valendo.
- A validação lado a lado (mesma entrada com e sem lote) fica documentada em `resultado-validacao-lotes-job-0051.md`; precisa de chave real, e sem chave a seção fica marcada como pendente.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [ ] 8.1 Testes vermelhos: dentro do limiar, uma chamada; acima, lotes de 7; alternativas no mesmo lote; união sem duplicar nem perder; lote 0 desliga; falha de um lote falha o conjunto; ordem original preservada.
- [ ] 8.2 Implementar os lotes no adapter (green), injetando o executor.
- [ ] 8.3 Ligar o executor na composição; atualizar `.env.example`; refatorar e rodar a suíte.

## Detalhes de Implementação

Techspec: "Decisões Principais > Sugestões em lotes" e "Riscos Conhecidos". PRD: F4, RF13 a RF15.

Complexidade: high. Dependências: 4.0.

## Critérios de Sucesso

- Resultado reunido com o mesmo formato e cada requisito exatamente uma vez.
- Com `ATS_SUGESTOES_TAMANHO_LOTE=0`, o comportamento é idêntico ao atual.

## Testes da Tarefa

- [ ] Testes de `GerarSugestoesAtsClient` (lotes).
- [ ] Regressão: `tests/curriculo` (`test_gerar_sugestoes_ats_client.py`) e `AnalisarAtsVaga`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/adapters/gerar_sugestoes_ats_client.py`
- `src/jobsync/entrypoints/api/dependencies.py`
- `src/jobsync/tests/curriculo/test_gerar_sugestoes_ats_client.py`
- `.env.example`
