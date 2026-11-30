# Tarefa 2.0: ATS gera e propaga os achados (GerarSugestoesAtsClient e AnalisarAtsVaga)

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

O gerador de sugestões do ATS passa a devolver `achados` na mesma chamada de IA, e `AnalisarAtsVaga` propaga o campo e os rótulos das experiências.

<requirements>
- Prompt e normalização produzem `AchadoAts` por requisito faltante, sem chamada de IA extra.
- Falha ou formato inesperado em `achados` não derruba `ajustes_de_redacao` e `lacunas`.
- `AnalisarAtsVagaInputDto` aceita `experiencias` (rótulos) e o output traz `achados`.
- A porta `gerar_separadas` ganha parâmetro opcional compatível.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 2.1 Testes do cliente (resposta com e sem achados, índice inválido) e do serviço (red).
- [ ] 2.2 Implementar porta, cliente e serviço (green).
- [ ] 2.3 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Visão Geral dos Componentes" e "Decisões Principais" (2). PRD: RF 8 e 9.

Complexidade: medium. Dependências: 1.0.

## Critérios de Sucesso

- Prompt e normalização produzem `AchadoAts` por requisito faltante, sem chamada de IA extra.
- Falha ou formato inesperado em `achados` não derruba `ajustes_de_redacao` e `lacunas`.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes do `GerarSugestoesAtsClient`, da porta e de `AnalisarAtsVaga`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/adapters/gerar_sugestoes_ats_client.py`
- `src/jobsync/curriculo/domain/gerar_sugestoes_ats_port.py`
- `src/jobsync/curriculo/service_layer/analisar_ats_vaga/dtos.py`
- `src/jobsync/curriculo/service_layer/analisar_ats_vaga/service.py`
