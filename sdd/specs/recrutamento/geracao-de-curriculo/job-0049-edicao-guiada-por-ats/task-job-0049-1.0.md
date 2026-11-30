# Tarefa 1.0: Domínio: AchadoAts, enums de destino e evidência e SugestoesAts.achados

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Cria o value object `AchadoAts` e os enums `DestinoDoConteudo` e `TipoDeEvidencia`, com a normalização de destino e índice, e estende `SugestoesAts` com `achados`.

<requirements>
- `AchadoAts` imutável, com requisito, `lacuna_real`, destino, tipo de evidência e índice da experiência.
- Destino desconhecido vira `RESPONSABILIDADE`; índice fora do intervalo vira `None`.
- `SugestoesAts.achados` com padrão vazio, sem quebrar `todas`.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 1.1 Escrever `TestAchadoAts` e o teste de `SugestoesAts.achados` (red).
- [ ] 1.2 Implementar o domínio (green).
- [ ] 1.3 Refatorar e rodar os testes do contexto `curriculo`.

## Detalhes de Implementação

Techspec: "Modelos de Dados". PRD: RF 8 a 10.

Complexidade: low. Dependências: nenhuma.

## Critérios de Sucesso

- `AchadoAts` imutável, com requisito, `lacuna_real`, destino, tipo de evidência e índice da experiência.
- Destino desconhecido vira `RESPONSABILIDADE`; índice fora do intervalo vira `None`.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes de `AchadoAts` e de `SugestoesAts`.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/achado_ats.py (novo)`
- `src/jobsync/curriculo/domain/sugestoes_ats.py`
- `src/jobsync/tests/curriculo/test_achado_ats.py (novo)`
