# Tarefa 2.0: Domínio: value objects, regra de sinalização, mapa de ações e casamento rascunho/perfil

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Criar o modelo de domínio da avaliação de coerência, sem dependência de provedor: `AvaliacaoSecao`, `AvaliacaoCoerencia`, `SecaoParaAvaliacao`, regra de sinalização, mapa fixo de ações sugeridas por dimensão e o casamento entre experiência do rascunho e do perfil.

<requirements>
- Value objects imutáveis (`dataclass(frozen=True)`) em `curriculo/domain/avaliacao_coerencia.py`.
- Score da seção é a média das dimensões; score geral usa `calcular_score_geral` sobre os scores das seções.
- Seção é sinalizada quando o score fica abaixo do limite de atenção ou a confiança é baixa; o limite é uma constante nomeada do domínio (provisória, calibrada na task 8.0).
- Mapa fixo `dimensão -> ação sugerida`, em texto, sem IA (RF7).
- Casamento por empresa e período normalizados (minúsculas, sem acento); sem correspondência, a base fica vazia e a fidelidade é sinalizada explicitamente.
- Matriz de dimensões por tipo de seção conforme a tech spec.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 2.1 Testes do cálculo de score e da sinalização, nas fronteiras (red).
- [x] 2.2 Testes do mapa de ações e da matriz de dimensões (red).
- [x] 2.3 Testes do casamento: acento, caixa, ausência, empresa repetida (red).
- [x] 2.4 Implementar o domínio (green).
- [x] 2.5 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Matriz de dimensões por seção", "Modelos de Dados" e decisão "Falha total em vez de resultado parcial". PRD: RF4 a RF7.

Complexidade: medium. Dependências: nenhuma.

## Critérios de Sucesso

- Score e sinalização seguem a regra da tech spec e ficam cobertos nas fronteiras.
- O domínio não depende de `adapters` nem de `entrypoints`.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [x] Testes dos value objects, da sinalização, do mapa de ações e do casamento.
- [x] Regressão: suíte do contexto `curriculo`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/avaliacao_coerencia.py (novo)`
- `src/jobsync/curriculo/domain/avaliacao_experiencia.py` (modelo)
- `src/jobsync/shared_kernel/domain/score_avaliacao.py`
- `src/jobsync/curriculo/domain/rascunho_curriculo_adaptado.py`
- `src/jobsync/perfil_estruturado/domain/perfil_estruturado.py`
