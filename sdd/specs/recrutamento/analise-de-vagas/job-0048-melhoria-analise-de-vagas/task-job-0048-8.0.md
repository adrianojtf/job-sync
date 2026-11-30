# Tarefa 8.0: Evidência por significado e anonimização

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-b-ats-ponderado.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Buscar evidência por significado para requisitos descritivos, com trechos selecionados, dados pessoais removidos e degradação segura sem Jev.

<requirements>
- `SelecionadorDeTrechos` e `AnonimizadorDeTexto` como Domain Services.
- `AvaliadorDeEvidenciaPort` e adaptador pelo Jev (Noul e Score).
- Faixas iniciais de Noul e trecho de apoio obrigatório para cobertura.
- Sem Jev, requisitos descritivos ficam incertos e o resultado traz alerta.
</requirements>

## Subtarefas

- [ ] 8.1 Implementar anonimizador e seletor de trechos.
- [ ] 8.2 Criar porta e adaptador de evidência.
- [ ] 8.3 Integrar ao `CalcularAtsScore` e à injeção de dependências.

## Detalhes de Implementação

Seguir `techspec-job-0048-b-ats-ponderado.md` (Tech Spec B). Dependências: 2.0, 7.0. Complexidade: high.

## Critérios de Sucesso

- Nenhum e-mail, telefone ou URL chega ao Jev.
- Sem trecho de apoio, nunca há cobertura.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes do anonimizador, do seletor, do adaptador com cliente fake e da degradação.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/ats_score/`
- `src/jobsync/shared_kernel/domain/`
- `src/jobsync/entrypoints/api/dependencies.py`
