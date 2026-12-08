# Tarefa 9.0: Título, orçamento de tamanho e projeto pessoal

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Enquadrar o currículo: título sob o nome, tamanho controlado e projeto pessoal sinalizado.

<requirements>
- `TituloDoCurriculo` deriva o título do cargo-alvo e da senioridade, nunca de cargo não exercido. Editável na revisão; o usuário confirma antes do PDF.
- `OrcamentoDeCurriculo` limita itens por experiência segundo antiguidade e relevância. Meta inicial de 2 páginas, constantes nomeadas e a calibrar.
- Experiência `PROJETO_PESSOAL` é sinalizada e comprimida quando pouco relevante. A ordem cronológica não muda.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 9.1 Testes vermelhos de título, orçamento e projeto pessoal.
- [ ] 9.2 Implementar os domínios e integrar no serviço de adaptação.
- [ ] 9.3 Campo de título na revisão e no cabeçalho do PDF; Vitest.
- [ ] 9.4 Refatorar e rodar a regressão.

## Detalhes de Implementação

RF22, RF23, RF24. Techspec: "Decisões Principais" (título, ordem cronológica).

Complexidade: medium. Dependências: 5.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/domain/titulo_do_curriculo.py (novo)`
- `curriculo/domain/orcamento_de_curriculo.py (novo)`
- `curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`
- `curriculo/adapters/gerador_pdf_client.py`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
