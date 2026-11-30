# Tarefa 3.0: Idioma padrão do currículo

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-d-idioma-padrao.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Detectar o idioma da descrição da vaga com o Jev e usá-lo como padrão do seletor de idioma do currículo, nas telas Ajustar para uma vaga e Descobrir vagas.

<requirements>
- `DetectorDeIdiomaPort` e adaptador Jev (Choice com português, inglês e outro), com padrão português em caso de falha ou confiança baixa.
- Caso de uso `DetectarIdiomaDaVaga` e rota `POST /v1/vagas/deteccoes-de-idioma`.
- Hook de frontend com atraso, mínimo de caracteres, cache e respeito à escolha manual.
</requirements>

## Subtarefas

- [ ] 3.1 Criar porta, VO `IdiomaDetectado` e caso de uso.
- [ ] 3.2 Criar o adaptador Jev e a rota com schemas.
- [ ] 3.3 Criar o hook `use-idioma-da-vaga` e ajustar `AjustarVagaPage.tsx`.
- [ ] 3.4 Ajustar `DescobrirVagasPage.tsx` conforme a spec D.

## Detalhes de Implementação

Seguir `techspec-job-0048-d-idioma-padrao.md` (Tech Spec D). Dependências: 2.0. Complexidade: medium.

## Critérios de Sucesso

- Vaga em inglês abre o seletor em inglês sem ação do usuário.
- Sem chave do Jev, o seletor segue em português e não há erro.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [ ] Testes unitários do detector, caso de uso e rota.
- [ ] Testes do hook (vitest).

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/vaga/`
- `src/jobsync/entrypoints/api/routers/vaga_router.py`
- `frontend/src/features/ajustar-vaga/`
- `frontend/src/features/descobrir-vagas/DescobrirVagasPage.tsx`
