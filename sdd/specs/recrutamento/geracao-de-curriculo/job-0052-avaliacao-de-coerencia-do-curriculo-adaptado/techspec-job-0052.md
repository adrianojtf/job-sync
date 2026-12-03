# Tech Spec JOB-0052 - Avaliação de coerência do currículo adaptado

PRD: `prd-job-0052.md`.

## Resumo Executivo

Um novo caso de uso, `AvaliarCoerenciaCurriculoAdaptado`, avalia o rascunho em revisão contra o perfil estruturado de origem e a vaga. O Jev (`ClienteJev.avaliar_scores`) emite o veredito: uma chamada por seção, com as perguntas de rubrica que cabem àquela seção. As chamadas rodam em paralelo no `ExecutorDeTarefas` já existente, que limita a concorrência por processo.

A solução segue o padrão de `avaliar_experiencia`: porta no domínio, adapter Jev, serviço, rota `POST` e dependência no `dependencies.py`. O frontend ganha um hook e um painel por analogia com `use-ats-do-rascunho.ts` e `PainelAts.tsx`. Nada é persistido. Não há mudança de banco.

## Arquitetura do Sistema

### Visão Geral dos Componentes

Fluxo: tela de revisão -> `POST` com o rascunho atual -> serviço carrega o perfil -> monta uma tarefa por seção -> adapter anonimiza e chama o Jev -> serviço agrega o score geral -> resposta.

**Novos**

| Componente | Local | Responsabilidade |
|---|---|---|
| `AvaliacaoCoerencia`, `AvaliacaoSecao`, `DimensaoCoerencia` | `curriculo/domain/avaliacao_coerencia.py` | Value objects: dimensões por seção, score geral e seções sinalizadas |
| `AvaliadorCoerenciaPort` | `curriculo/domain/avaliador_coerencia_port.py` | Contrato: avalia uma seção contra a base e a vaga |
| `AvaliadorCoerenciaJevClient` | `curriculo/adapters/avaliador_coerencia_jev_client.py` | Rubricas `PerguntaScore`, anonimização e tradução para o domínio |
| `AvaliarCoerenciaCurriculoAdaptado` (+ `dtos`, `validator`, `exceptions`) | `curriculo/service_layer/avaliar_coerencia_curriculo_adaptado/` | Orquestra: carrega perfil, monta tarefas, paraleliza, agrega |
| `AvaliarCoerenciaRequest` / `AvaliacaoCoerenciaResponse` | `entrypoints/api/schemas/curriculo.py` (ou `avaliacao.py` para a resposta) | Contrato HTTP |
| Rota `POST /curriculos/avaliacoes-coerencia` | `entrypoints/api/routers/curriculo_router.py` | Entrada HTTP |
| `obter_service_avaliar_coerencia` + `ServiceAvaliarCoerenciaDep` | `entrypoints/api/dependencies.py` | Composição |
| `use-coerencia-do-rascunho.ts`, `PainelCoerencia.tsx` + botão | `frontend/src/features/ajustar-vaga/` | Estado da avaliação e UI |
| Tipos e método `avaliarCoerencia` | `frontend/src/api/api-client.ts`, `http-api-client.ts`, `tipos.ts`, `schema.d.ts` | Cliente da API |

**Reutilizados sem alteração:** `ClienteJev`, `ResultadoDimensaoAvaliacao`, `calcular_score_geral`, `ExecutorDeTarefas`, `PerfilEstruturadoRepository`, `anonimizar_para_envio`, `RascunhoCurriculoAdaptadoSchema`, `medir_etapa`.

**Modificados:** `curriculo_router.py`, `dependencies.py`, `schemas/__init__.py`, `README.md` (seção Endpoints de avaliação), `RevisaoCurriculoAdaptado.tsx` (botão e painel).

## Design de Implementação

### Interfaces Principais

```python
class AvaliadorCoerenciaPort(ABC):
    @abstractmethod
    def avaliar(self, secao: SecaoParaAvaliacao, base: str, descricao_vaga: str) -> AvaliacaoSecao: ...

class AvaliarCoerenciaCurriculoAdaptado:
    def __init__(self, avaliador: AvaliadorCoerenciaPort, perfis: PerfilEstruturadoRepository,
                 executor: ExecutorDeTarefas) -> None: ...
    def executar(self, entrada: AvaliarCoerenciaInputDto) -> AvaliacaoCoerencia: ...
```

`SecaoParaAvaliacao` carrega tipo (resumo, experiência ou competências), rótulo, texto e as dimensões aplicáveis. `base` é o texto do perfil que sustenta aquela seção.

### Matriz de dimensões por seção

| Dimensão | Resumo | Experiência | Competências | Rascunho inteiro |
|---|---|---|---|---|
| `fidelidade_perfil` | sim | sim | sim | não |
| `plausibilidade_conquistas` | não | sim | não | não |
| `aderencia_vaga` | sim | sim | sim | não |
| `coerencia_interna` | não | não | não | sim |
| `consistencia_idioma` | não | não | não | sim |

"Rascunho inteiro" é uma tarefa extra que recebe um texto consolidado, para detectar contradições entre seções (por exemplo, anos de experiência no resumo contra as datas). Total de chamadas: 1 + 1 + N experiências + 1 competências = N + 3, com uma pergunta de rubrica agrupada por chamada.

### Escolha dos tipos de pergunta do Jev

- Rubricas de 5 níveis (`PerguntaScore`) para todas as dimensões, o mesmo formato de `avaliador_experiencia_jev_client.py`. Isso mantém a normalização em 0 a 100 e a confiança.
- `PerguntaNoul` (sim ou não) não entra no MVP: a rubrica ordinal já cobre a graduação e simplifica a UI.
- Instruções de `fidelidade_perfil` devem dizer que a base é o único fato aceito e que não se verifica fato externo.

### Modelos de Dados

Sem esquema de banco. Os modelos são imutáveis (`dataclass(frozen=True)`):

```python
@dataclass(frozen=True)
class AvaliacaoSecao:
    tipo: TipoSecaoAvaliada
    rotulo: str                      # ex: "Experiência: Dev Python na Acme"
    dimensoes: Mapping[str, ResultadoDimensaoAvaliacao]
    score: int                       # média das dimensões da seção
    sinalizada: bool                 # score < LIMITE_DE_ATENCAO ou confiança baixa

@dataclass(frozen=True)
class AvaliacaoCoerencia:
    secoes: tuple[AvaliacaoSecao, ...]
    score_geral: int                 # calcular_score_geral sobre os scores das seções
```

A ação sugerida (RF7) é um mapa fixo `dimensão -> texto` no domínio. Não há geração de texto por IA.

Casamento rascunho e perfil: a experiência do rascunho é associada à do perfil por empresa e período normalizados (minúsculas, sem acento). Sem correspondência, a base fica vazia e a fidelidade da seção é sinalizada de forma explícita ("sem correspondência no perfil"), sem chamar o Jev para essa dimensão.

### Endpoints de API

`POST /v1/curriculos/avaliacoes-coerencia`

- Corpo: `perfil_identificador`, `descricao_vaga`, `idioma_alvo`, `curriculo_em_edicao` (`RascunhoCurriculoAdaptadoSchema`, o mesmo schema da análise ATS).
- 200: `score_geral` e `secoes[]` com `tipo`, `rotulo`, `score`, `sinalizada`, `dimensoes{score, nivel, confianca}` e `acoes_sugeridas[]`. O schema reaproveita `ResultadoDimensaoAvaliacaoResponse`.
- 422: perfil ausente, rascunho vazio ou vaga vazia.
- 404: perfil não encontrado para o usuário autenticado (a rota herda `exigir_perfil_da_requisicao`).
- 502: Jev indisponível (`ProblemaResponse`, como a avaliação de experiência).

O rascunho vai no corpo para refletir edições não salvas. O perfil é lido no servidor, para que a base de comparação não venha do cliente.

## Pontos de Integração

- Jev (TypeSafe): `TYPESAFE_API_KEY` e `TYPESAFE_MODEL`, já existentes. Sem chave, `obter_cliente_jev` falha. A rota responde 502 e o frontend mostra o botão como indisponível.
- Erros do provedor: `RuntimeError` e `ValueError` do adapter são convertidos em `AvaliacaoCoerenciaIndisponivel`, como em `AvaliarExperiencia`. Se uma tarefa falha, o `ExecutorDeTarefas` relança a primeira exceção e a avaliação inteira falha, sem resultado parcial no MVP (decisão de simplicidade; ver Questões em Aberto).
- Anonimização: adapter aplica `anonimizar_para_envio` ao texto da seção e ao da base antes de enviar.

## Abordagem de Testes

TDD, na ordem Red-Green-Refactor, conforme `.windsurf/rules/testing-rules.md`.

### Testes Unidade

- **Domínio** (`tests/curriculo/`): cálculo de score da seção e do geral, regra de sinalização (limite e confiança), mapa de ações, casamento perfil/rascunho (acento, caixa, ausência).
- **Serviço**: com `AvaliadorCoerenciaPort` falso e `ExecutorSequencial` (já existe em `shared_kernel/domain/executor_de_tarefas_port.py`): monta as tarefas certas por tipo de seção, trata perfil ausente, converte erro em indisponibilidade, mantém a ordem de saída.
- **Adapter Jev**: com `cliente` falso do `ClienteJev`, como em `test_avaliador_experiencia_jev_client.py`: perguntas enviadas por tipo de seção, tradução das respostas, anonimização do texto enviado.
- **API**: `tests/entrypoints/api/` com serviço falso: 200, 404, 422, 502. Schema OpenAPI atualizado.
- **Frontend**: `use-coerencia-do-rascunho.test.tsx` (estado carregando, erro, desatualizada após edição, variação do score) e `PainelCoerencia.test.tsx`. Mesmo estilo de `use-ats-do-rascunho.test.tsx`.

### Testes de avaliação de qualidade

Estender `tests/avaliacao_analises` com gabaritos: rascunho fiel, rascunho com experiência inventada, rascunho com contradição de anos. O objetivo é verificar que o limite de atenção distingue os casos (calibração do limite do PRD). Execução manual, fora do CI, como os gabaritos atuais (conferir o `LEIA-ME.md`).

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Spike de medição: chamadas do Jev por seção com um currículo real, para validar a latência e a qualidade das rubricas (decide a paralelização, como no JOB-0051).
2. Domínio: value objects, mapa de ações, casamento perfil/rascunho.
3. Porta e adapter Jev, com a matriz de dimensões.
4. Serviço, DTOs, validador e exceção.
5. Schemas, rota, dependência e documentação OpenAPI.
6. Frontend: cliente da API, hook, painel e botão.
7. Gabaritos de avaliação e README.

### Dependências Técnicas

- Chave e modelo do Jev disponíveis no ambiente de teste.
- Prototipação do painel (extensão do protótipo de revisão).
- Nenhuma migração de banco.

## Monitoramento e Observabilidade

- `medir_etapa("avaliar_coerencia_curriculo", secoes=N)` no total e `medir_etapa("avaliar_secao_coerencia", tipo=...)` por tarefa, para acompanhar a meta de latência.
- Log em `INFO`: número de seções, score geral, quantas sinalizadas, status. Log em `WARNING` na indisponibilidade do provedor.
- Nunca registrar texto do currículo, da vaga nem dados pessoais.

## Considerações Técnicas

### Decisões Principais

- **Porta própria para o perfil (desvio da versão inicial desta spec):** o serviço recebe `PerfilDeOrigemPort`, definida em `curriculo/domain/`, e não `PerfilEstruturadoRepository`. O domínio `perfil_estruturado` já importa `curriculo`; importar no sentido contrário criaria ciclo entre domínios e quebraria o contrato do `lint-imports`. A implementação da porta, que lê o perfil pelo `PerfilEstruturadoRepository` e converte para `PerfilDeOrigem`, fica na composição (`entrypoints/api`), como já acontece em `curriculo_pre_montado.py`. A porta `AvaliadorCoerenciaPort.avaliar` também recebe `termos_pessoais` para a anonimização.

- **Jev como juiz:** reprodutível e padrão do projeto. Alternativa rejeitada: OpenAI com texto livre, que dá justificativa por trecho mas varia entre chamadas e é custo e latência extras. Fica como fase 2.
- **Por seção (opção B do debate):** o usuário sabe onde agir. Custa N+3 chamadas, mitigado por paralelismo limitado.
- **Rascunho no corpo, perfil no servidor:** reflete edições e impede que o cliente forje a base.
- **Sem persistência nem cache no MVP:** simplicidade (KISS/YAGNI). O RF13 do PRD entra como otimização condicionada à medição; se for aceito, um cache em memória por hash do rascunho e da vaga, no padrão de `analisador_de_vaga_com_cache`.
- **Falha total em vez de resultado parcial:** evita um score geral enganoso com seções faltando.

### Riscos Conhecidos

- **Latência com muitas experiências:** o teto de chamadas simultâneas por processo (`JOBSYNC_MAX_CHAMADAS_IA`, padrão 6) pode serializar parte do trabalho. Mitigação: o spike da etapa 1 e agrupamento de perguntas por chamada.
- **Casamento perfil/rascunho frágil:** o usuário pode editar empresa ou período. Mitigação: sinalização explícita de "sem correspondência", sem falso negativo silencioso.
- **Falsos alertas de fidelidade:** a IA reescreve para a vaga, e reescrita legítima pode parecer invenção. Mitigação: rubrica que separa reformulação de afirmação nova, e calibração com gabaritos.
- **Falsa sensação de garantia:** a UI e o README devem dizer que não há verificação factual externa.
- **Privacidade:** o rascunho e a base têm dados pessoais. Mitigação: anonimização e ausência de log de conteúdo.

### Conformidade com Padrões

Regras de `.windsurf/rules/` consideradas: `code-design-standards.md` (camadas domain, service_layer e adapters; nomenclatura por domínio), `back-end-general-rules.md`, `general-rules.md`, `testing-rules.md` (TDD). Princípios de `AGENTS.md`: Hexagonal, DDD, SOLID e Tell Don't Ask (o domínio decide a sinalização). Sem desvios previstos.

### Arquivos relevantes e dependentes

- `src/jobsync/shared_kernel/adapters/cliente_jev_client.py`
- `src/jobsync/shared_kernel/domain/score_avaliacao.py`
- `src/jobsync/shared_kernel/adapters/executor_de_tarefas_em_threads.py`
- `src/jobsync/curriculo/adapters/avaliador_experiencia_jev_client.py` (modelo do adapter)
- `src/jobsync/curriculo/service_layer/avaliar_experiencia/` (modelo do serviço)
- `src/jobsync/curriculo/domain/rascunho_curriculo_adaptado.py`
- `src/jobsync/perfil_estruturado/domain/perfil_estruturado_repository.py`
- `src/jobsync/curriculo/adapters/anonimizacao_do_contexto.py`
- `src/jobsync/entrypoints/api/routers/curriculo_router.py`, `dependencies.py`, `schemas/curriculo.py`, `schemas/avaliacao.py`
- `frontend/src/features/ajustar-vaga/` (`RevisaoCurriculoAdaptado.tsx`, `use-ats-do-rascunho.ts`, `PainelAts.tsx`)
- `src/jobsync/tests/avaliacao_analises/`

## Questões em Aberto

1. Latência real das N+3 chamadas (resultado do spike) e se o agrupamento de dimensões por chamada é suficiente. Aguarda a medição da task 1.0, pendente de execução humana (`spike/resultado-spike-job-0052.md`).
2. Aceitar resultado parcial quando só uma seção falha?
3. Valor do limite de atenção e da confiança mínima, a calibrar com os gabaritos. Os valores provisórios (score 60, confiança 0,5) estão no domínio; a medição da task 1.0 (pendente de execução humana) dá a primeira referência e a calibração final é da task 8.0.
4. Cache de resultado idêntico (RF13): incluir no MVP ou depois?

### Estado após a task 8.0

- Questão 1 (latência) e questão 3 (limite e confiança): **continuam abertas**. A sessão de desenvolvimento não tinha `TYPESAFE_API_KEY` nem rede liberada para o host do Jev, então nenhum número foi medido. Os gabaritos (`tests/avaliacao_analises/gabaritos_coerencia`), a medição e a sugestão de limite estão prontos. Execute `test_medicao_coerencia_local.py` (ver `LEIA-ME.md`) e o script do spike, e registre os números em `spike/resultado-spike-job-0052.md` e em `resultados-calibracao-coerencia.md`. Só então altere `LIMITE_DE_ATENCAO` e `CONFIANCA_MINIMA`. Os valores atuais (60 e 0,5) seguem provisórios.
- Questão 2 (resultado parcial): decidida como "não" no MVP; a falha de uma seção derruba a avaliação. Reabrir se a taxa de falha por seção mostrar que o custo para o usuário é alto.
- Questão 4 (cache): fora do MVP. A avaliação só roda sob demanda, então o custo recai no clique.
- A medição de calibração envia o perfil inteiro como base de cada experiência. Em produção a base é só a experiência casada. O resultado serve de guia, não de prova.
