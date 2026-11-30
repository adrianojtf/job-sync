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

- [x] 6.1 Mover `menciona_tecnologia` e criar o catálogo.
- [x] 6.2 Implementar o casamento léxico em `CalcularAtsScore`.
- [x] 6.3 Tratar versão, grupos e nível de ensino.
- [x] 6.4 Ampliar `ResultadoAtsScore` mantendo `requisitos_faltantes`.

## Detalhes de Implementação

Observações da implementação:

- `menciona_tecnologia` subiu para `shared_kernel/domain/menciona_termo.py` (junto de `normalizar_texto` e `menciona_termo`, que ignoram acento e caixa); `curriculo.domain.equivalencia_tecnologia` reexporta a função.
- O `CalcularAtsScore` usa, nesta task, uma **nota de transição**: média da cobertura com os valores iniciais da spec B (coberto 1, adjacente 0,7, parcial 0,5, incerto 0,5, ausente 0). Grupos pesam uma vez; idioma, soft skill e contexto ficam fora. A nota por importância (barreira mais ranking), a análise inconclusiva e os anos ficam na task 7.0.
- O casamento léxico só distingue `APENAS_CITADO`; `COBERTO_COM_EVIDENCIA` vem com a evidência por significado (task 8.0).
- Limites conhecidos do léxico: "SOLID" continua casando com o adjetivo "solid" do perfil, porque os nomes dos requisitos chegam em minúsculas; o alias "go" pode casar com a palavra inglesa "go". Ambos são tratados pela etapa de evidência.
- Medição, com as mesmas listas de requisitos usadas na linha de base e sem grupos: caso 003 de 32 para 41, caso 004 de 22 para 39, caso 007 de 27 para 41, caso 008 de 18 para 24.
- O teste do medidor da task 1.0 que documentava o falso positivo Java/JavaScript passou a exigir ausência de falso positivo.

Seguir `techspec-job-0048-b-ats-ponderado.md` (Tech Spec B). Dependências: 4.0. Complexidade: high.

## Critérios de Sucesso

- Java não casa com JavaScript, Git não casa com digital, ORM não casa com platforms.
- Golang casa com Go; REST APIs com RESTful APIs; grupos e versões tratados.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes unitários por falha dos casos de referência.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/ats_score/domain/`
- `src/jobsync/shared_kernel/domain/`
- `src/jobsync/curriculo/domain/equivalencia_tecnologia.py`
