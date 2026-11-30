# Tarefa 6.0: Casamento léxico e catálogo

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-b-ats-ponderado.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Reescrever o casamento entre requisitos e currículo com regras determinísticas: palavra inteira, catálogo de equivalências, versão, grupos e nível de ensino.

<requirements>
- Mover `menciona_tecnologia` para `shared_kernel`, mantendo a reexportação.
- Catálogo estático de equivalências em português e inglês, com hierarquia e categoria.
- Versão parcial, grupos "ou" e nível de ensino.
- `ResultadoAtsScore` ampliado com avaliações e situação por requisito.
</requirements>

## Subtarefas

- [ ] 6.1 Mover `menciona_tecnologia` e criar o catálogo.
- [ ] 6.2 Implementar o casamento léxico em `CalcularAtsScore`.
- [ ] 6.3 Tratar versão, grupos e nível de ensino.
- [ ] 6.4 Ampliar `ResultadoAtsScore` mantendo `requisitos_faltantes`.

## Detalhes de Implementação

Seguir `techspec-job-0048-b-ats-ponderado.md` (Tech Spec B). Dependências: 4.0. Complexidade: high.

## Critérios de Sucesso

- Java não casa com JavaScript, Git não casa com digital, ORM não casa com platforms.
- Golang casa com Go; REST APIs com RESTful APIs; grupos e versões tratados.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários por falha dos casos de referência.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/ats_score/domain/`
- `src/jobsync/shared_kernel/domain/`
- `src/jobsync/curriculo/domain/equivalencia_tecnologia.py`
