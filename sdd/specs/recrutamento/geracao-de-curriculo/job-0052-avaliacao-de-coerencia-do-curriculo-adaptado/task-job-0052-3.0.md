# Tarefa 3.0: Porta AvaliadorCoerenciaPort e adapter AvaliadorCoerenciaJevClient

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Definir a porta de avaliação por seção e implementar o adapter do Jev com as rubricas `PerguntaScore` da matriz de dimensões, anonimização do texto e tradução das respostas para o domínio.

<requirements>
- Porta `AvaliadorCoerenciaPort.avaliar(secao, base, descricao_vaga) -> AvaliacaoSecao` em `curriculo/domain/`.
- Rubricas de cinco níveis por dimensão, no formato de `avaliador_experiencia_jev_client.py`; a de fidelidade diz que a base é o único fato aceito e que não há verificação externa, e separa reformulação de afirmação nova.
- Apenas as perguntas aplicáveis ao tipo de seção entram na chamada.
- Texto da seção e da base passam por `anonimizar_para_envio` antes de sair para o provedor.
- Erros do provedor sobem como `RuntimeError` ou `ValueError`, como nos adapters existentes.
- Seção sem base (sem correspondência) não chama o Jev para a fidelidade.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 3.1 Testes do adapter com `ClienteJev` falso: perguntas por tipo, tradução das respostas, anonimização, seção sem base (red).
- [ ] 3.2 Implementar porta e adapter (green).
- [ ] 3.3 Refatorar e rodar os testes.

## Detalhes de Implementação

Techspec: "Interfaces Principais", "Escolha dos tipos de pergunta do Jev" e "Pontos de Integração". PRD: RF4, RF5, RF12.

Complexidade: high. Dependências: 2.0.

## Critérios de Sucesso

- Cada tipo de seção envia só as dimensões da matriz.
- Nenhum texto ou dado pessoal sem anonimização chega ao cliente do Jev.
- Nenhuma regressão em relação à linha de base dos testes.

## Testes da Tarefa

- [ ] Testes de `AvaliadorCoerenciaJevClient` (espelham `test_avaliador_experiencia_jev_client.py`).
- [ ] Regressão: suíte do contexto `curriculo`.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/curriculo/domain/avaliador_coerencia_port.py (novo)`
- `src/jobsync/curriculo/adapters/avaliador_coerencia_jev_client.py (novo)`
- `src/jobsync/curriculo/adapters/avaliador_experiencia_jev_client.py` (modelo)
- `src/jobsync/curriculo/adapters/anonimizacao_do_contexto.py`
- `src/jobsync/shared_kernel/adapters/cliente_jev_client.py`
- `src/jobsync/tests/curriculo/test_avaliador_experiencia_jev_client.py` (modelo)
