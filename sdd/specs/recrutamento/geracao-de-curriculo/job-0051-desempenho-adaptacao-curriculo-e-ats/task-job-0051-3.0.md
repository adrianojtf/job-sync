# Tarefa 3.0: Spike: investigar os 55 s da análise da vaga

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

A chamada isolada `analisar_vaga` leva 55 a 59 s e a causa é desconhecida. Um script fora do código de produção compara alternativas e registra tempo e qualidade. O resultado é uma decisão escrita; qualquer adoção vira task nova.

<requirements>
- Script em `sdd/specs/.../job-0051-.../spike/spike_analise_vaga.py`; não é importado pelo código de produção.
- Compara, em 3 vagas reais (`files_examples/` e vagas do usuário): (a) linha de base; (b) esforço de raciocínio menor, só se o modelo aceitar o parâmetro; (c) prompt e saída enxutos; (d) outro modelo, só como medição.
- Para cada variante registra tempo (várias execuções, mediana) e qualidade: os requisitos extraídos são iguais aos da linha de base? Mostra a diferença.
- Precisa de `OPENAI_API_KEY`. Sem chave na sessão, entregar o script pronto e testado com cliente falso e deixar o resultado marcado como pendente de execução humana. Não inventar números.
- Registrar a decisão em `spike/resultado-spike-job-0051.md`.
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [x] 3.1 Escrever o script (cliente injetável) e um teste com cliente falso.
- [ ] 3.2 Rodar com chaves reais, se houver, e preencher a tabela de tempo e qualidade. (pendente de execução humana: exige OPENAI_API_KEY)
- [ ] 3.3 Escrever a decisão: adotar, não adotar ou nova task. (pendente de execução humana: exige OPENAI_API_KEY)

## Detalhes de Implementação

Techspec: "Sequenciamento > Fase 2" e "Riscos Conhecidos" (a análise pode não ter correção simples). PRD: F5, RF16, RF17.

Complexidade: medium. Dependências: nenhuma (roda em paralelo).

## Critérios de Sucesso

- Há tabela com tempo e qualidade por variante, ou o aviso explícito de que a execução real está pendente.
- Nenhuma mudança no código de produção.

## Testes da Tarefa

- [x] Teste do script com cliente falso.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `sdd/specs/recrutamento/geracao-de-curriculo/job-0051-desempenho-adaptacao-curriculo-e-ats/spike/ (novo)`
- `src/jobsync/vaga/adapters/job_description_analyzer_client.py (leitura)`
- `src/jobsync/shared_kernel/adapters/cliente_openai_client.py (leitura)`
