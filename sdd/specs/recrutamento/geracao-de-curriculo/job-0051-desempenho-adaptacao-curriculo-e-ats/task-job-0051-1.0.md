# Tarefa 1.0: Cache da análise da vaga: AnalisadorDeVagaComCache (Decorator)

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Um Decorator de `JobDescriptionAnalyzerPort` guarda a `AnaliseVaga` por hash da descrição, com validade e limite, e com chamada única por vaga quando várias solicitações chegam juntas. Elimina a reanálise de 55 a 59 s medida no ATS e na adaptação.

<requirements>
- Chave `sha256(descricao.strip())`; guarda só sucesso (falha não entra no cache e a tentativa seguinte chama o delegado).
- Validade padrão de 1200 s (20 minutos) e máximo de 128 entradas, configuráveis pelo construtor; ao passar do limite descarta a entrada mais antiga.
- Chamada única por chave: N threads pedindo a mesma vaga chamam o delegado 1 vez e as outras esperam o resultado.
- Registra `etapa=cache_analise_vaga cache=hit|miss|espera` no logger `jobsync.medicao`, sem texto da vaga.
- Relógio injetável para testes; implementação thread-safe; `AnaliseVaga` já é `frozen`, então o objeto guardado pode ser devolvido sem cópia.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
- Antes de começar, rodar a suíte e anotar a linha de base (ver `prompt-execucao-job-0051.md`, seção Ambiente).
</requirements>

## Subtarefas

- [x] 1.1 Testes vermelhos: miss e depois hit; expiração por validade; descarte pelo limite; falha não guardada; chamada única sob concorrência (delegado chamado 1 vez com N threads); chaves diferentes não colidem; log sem texto da vaga.
- [x] 1.2 Implementar `AnalisadorDeVagaComCache` (green).
- [x] 1.3 Refatorar, rodar a suíte de `vaga` e o import-linter.

## Detalhes de Implementação

Techspec: "Design de Implementação > Interfaces Principais" (regras do cache), "Decisões Principais" (Decorator) e "Monitoramento e Observabilidade". PRD: RF1 a RF4, RF18, RF19.

Complexidade: medium. Dependências: nenhuma.

## Critérios de Sucesso

- Segunda análise da mesma descrição não chama o delegado dentro da validade.
- Sob concorrência, uma única chamada ao delegado por vaga.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Testes de `AnalisadorDeVagaComCache` em `src/jobsync/tests/vaga/`.
- [x] Regressão: suíte `tests/vaga` e `lint-imports`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/vaga/adapters/analisador_de_vaga_com_cache.py (novo)`
- `src/jobsync/vaga/domain/job_description_analyzer_port.py`
- `src/jobsync/shared_kernel/domain/medicao_de_etapa.py`
- `src/jobsync/tests/vaga/test_analisador_de_vaga_com_cache.py (novo)`
