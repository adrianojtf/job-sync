# Tarefa 1.0: Contato, períodos localizados e metadados do PDF

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Entregar o que não depende de IA nem de mudança de perfil: `ContatoDoCandidato` (telefone, cidade/UF, LinkedIn normalizado), formatação de período por idioma alvo e metadados do PDF.

<requirements>
- `ContatoDoCandidato` normaliza o LinkedIn: valida a URL, codifica o `href` (percent-encoding) e avisa quando o slug tem caractere não ASCII.
- `Periodo` formata para o idioma alvo ("Atual" ou "Present", mês no idioma) sem alterar as datas.
- `GeradorPdfClient` define `title`, `author`, `subject`, `creator` e `producer` no `SimpleDocTemplate` (ReportLab 5.0.1 aceita todos).
- O cabeçalho mostra telefone e cidade/UF quando existem. Uma coluna e texto extraível permanecem.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 1.1 Testes vermelhos de `ContatoDoCandidato` e de `Periodo` (formatação por idioma).
- [x] 1.2 Testes vermelhos do PDF: metadados lidos com `pypdf`, cabeçalho com contato, ordem do texto no `pdftotext`.
- [x] 1.3 Implementar VO, formatação e metadados; adaptar `Curriculo` e `RascunhoCurriculoAdaptado` para carregar o contato.
- [x] 1.4 Refatorar e rodar a regressão de `test_gerador_pdf_client.py`.

## Detalhes de Implementação

RF21, RF25, RF26, RF27. Techspec: "Visão Geral dos Componentes" (contato, periodo) e "Testes Unidade" (PDF).

Complexidade: low. Dependências: nenhuma.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [x] Testes de unidade dos componentes novos e alterados.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `shared_kernel/domain/contato.py (novo)`
- `shared_kernel/domain/periodo.py`
- `curriculo/domain/curriculo.py`
- `curriculo/domain/rascunho_curriculo_adaptado.py`
- `curriculo/adapters/gerador_pdf_client.py`
- `tests/curriculo/test_gerador_pdf_client.py`
