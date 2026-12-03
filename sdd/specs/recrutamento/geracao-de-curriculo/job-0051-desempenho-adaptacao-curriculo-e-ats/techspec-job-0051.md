# Especificação Técnica

- **Código**: `JOB-0051`
- **PRD**: `prd-job-0051.md` (mesma pasta)

## Resumo Executivo

A solução ataca as duas causas medidas da lentidão: trabalho repetido e trabalho independente executado em fila. Um **Decorator** sobre o analisador de vaga guarda a análise por hash da descrição (com chamada única por vaga). Um **executor de tarefas** (porta em `shared_kernel/domain`, adapter com pool de threads e teto global) permite paralelizar seções, experiências e avaliações sem que o serviço conheça threads. Um endpoint de **pré-análise** aquece o cache enquanto o candidato revisa a vaga. Sugestões de ATS em lotes e a investigação dos 55 s ficam em fases próprias, atrás de configuração.

Tudo parte de medições reais e de duas verificações no código: `AnaliseVaga` é `@dataclass(frozen=True)` (seguro para cachear) e só as seções PERFIL e TECNOLOGIAS usam as equivalências do plano (`ajustador_texto_client.py`), então as demais seções não dependem do plano. A thread-safety do SDK do Jev foi **verificada** (documentação oficial, código e teste; ver Pontos de Integração). Resta **a verificar** se o modelo da OpenAI aceita o parâmetro `reasoning` (spike da fase 2).

## Arquitetura do Sistema

### Visão Geral dos Componentes

Novos:

- `shared_kernel/domain/executor_de_tarefas_port.py`: porta `ExecutorDeTarefas` e `ExecutorSequencial` (padrão e usado em testes).
- `shared_kernel/adapters/executor_de_tarefas_em_threads.py`: pool de threads com semáforo global de chamadas externas.
- `vaga/adapters/analisador_de_vaga_com_cache.py`: `AnalisadorDeVagaComCache`, Decorator de `JobDescriptionAnalyzerPort`.
- `vaga/service_layer/pre_analisar_vaga/` (`service.py`, `dtos.py`, `validator.py`): caso de uso `PreAnalisarVaga`.
- `POST /v1/vagas/pre-analises` em `entrypoints/api/routers/vaga_router.py` e schema correspondente.
- Frontend: chamada de pré-análise em `AjustarVagaPage.tsx` e método no `ApiClient`.

Modificados:

- `AdaptarCurriculoParaVaga` (`service.py`): ondas paralelas via `ExecutorDeTarefas`.
- `GerarSugestoesAtsClient`: lotes paralelos (fase 4, configurável).
- `ClienteOpenAI` e `ClienteJev`: timeout, retries e reaproveitamento.
- `entrypoints/api/dependencies.py`: clientes e analisador como singletons de processo.
- `medicao_de_etapa.py` (já existente) segue sem mudanças; o cache registra o próprio campo `cache`.

Fluxo de dados da adaptação (as ondas respeitam as dependências, e o resultado é montado na ordem original):

1. **Onda 1** (paralela): avaliar descrição da vaga, extrair currículo (só PDF) e analisar vaga.
2. **Onda 2**: identificar equivalências (3,6 s; depende da análise e das experiências).
3. **Onda 3** (paralela): todas as seções de texto e todas as experiências. Tecnologias usa `selecionar_competencias`, que depende só do plano e roda antes da onda.
4. **Onda 4** (paralela): avaliação Jev das experiências.

Caminho crítico estimado: 55,5 + 3,6 + 11,9 + 0,3 ≈ 71 s sem cache; com a análise em cache, ≈ 16 s. São projeções a partir dos tempos medidos, não medições.

## Design de Implementação

### Interfaces Principais

```python
# shared_kernel/domain/executor_de_tarefas_port.py
class ExecutorDeTarefas(Protocol):
    def executar_todas(self, tarefas: Sequence[Callable[[], T]]) -> tuple[T, ...]:
        """Roda as tarefas e devolve os resultados na ordem de entrada.

        Na primeira exceção, cancela o que não começou e a relança.
        """

class ExecutorSequencial:  # padrão: mesmo comportamento de hoje
    def executar_todas(self, tarefas): return tuple(t() for t in tarefas)
```

```python
# vaga/adapters/analisador_de_vaga_com_cache.py
class AnalisadorDeVagaComCache(JobDescriptionAnalyzerPort):
    def __init__(self, delegado, validade_s=1200, maximo=128, relogio=time.monotonic): ...
    def analisar(self, descricao_vaga: str) -> AnaliseVaga: ...
```

Regras do cache: chave `sha256(descricao.strip())`; guarda só sucesso (falha não entra); `threading.Lock` por chave para chamada única (quem chega junto espera o resultado do primeiro); expiração por TTL; ao passar do limite, descarta a entrada mais antiga; registra `etapa=cache_analise_vaga cache=hit|miss|espera`.

Adaptação (esboço da onda 3, sem mudar a regra de negócio):

```python
tarefas = [lambda s=s: self._ajustar_secao(s, contexto, plano, selecao) for s in secoes_de_texto]
tarefas += [lambda i=i, e=e: self._ajustar_experiencia(ajustador, i, e, contexto, plano, total)
            for i, e in enumerate(experiencias)]
resultados = self._executor.executar_todas(tarefas)  # ordem preservada: seções, depois experiências
```

### Modelos de Dados

Sem mudança de modelo de domínio nem de banco. Novos tipos:

- Configuração por variável de ambiente (padrões entre parênteses): `JOBSYNC_MAX_CHAMADAS_IA` (6), `JOBSYNC_CACHE_ANALISE_VAGA_TTL_S` (1200, ou 20 minutos), `JOBSYNC_CACHE_ANALISE_VAGA_MAX` (128), `OPENAI_TIMEOUT_S` (120), `OPENAI_MAX_RETRIES` (2), `ATS_SUGESTOES_TAMANHO_LOTE` (7; 0 = sem lotes) e `ATS_SUGESTOES_LIMIAR_LOTES` (8: abaixo ou igual a isso, uma chamada só).
- DTOs de `PreAnalisarVaga`: entrada `descricao_vaga: str` e `perfil_identificador: str`; sem saída além de "aceito".

### Endpoints de API

- `POST /v1/vagas/pre-analises`: corpo `{descricao_vaga}`; responde `202 Accepted` sem corpo útil e executa a análise em segundo plano (`BackgroundTasks`). Autenticação, CSRF e padrões dos demais endpoints de vaga. Descrição vazia: `422`. Limite por pessoa reaproveitando o padrão de `LimitadorLeituraVagaEmMemoria`; limite excedido: `429` com o problema já usado nos outros endpoints. Falhas da análise em segundo plano só vão para o log (`WARNING`, sem texto).
- Contratos existentes (`rascunhos-adaptados`, `analises-ats`) não mudam.

## Pontos de Integração

- **OpenAI**: o `OpenAI()` passa a ser criado uma vez por processo, com `timeout` e `max_retries` explícitos. O SDK da OpenAI é thread-safe, então a mesma instância atende as threads do executor.
- **Jev (`typesafe_sdk`)**: **verificado**. A documentação oficial do SDK Python diz que o `TypeSafeClient` "can be shared between threads" e manda reutilizar a instância (`https://docs.typesafe.ai/sdk/python/usage/advanced.md`, seções "Reuse clients" e "Create a client per thread"). O cliente por thread só é recomendado sob carga alta (centenas de requisições por segundo), e o pool padrão tem até 100 conexões; com no máximo 6 chamadas simultâneas, uma instância por processo basta. Confirmação adicional no código do `typesafe-sdk` 0.6.0 (versão fixada no projeto): o estado de cada chamada é local e a política de retry é copiada a cada chamada. Um teste com 64 threads e 512 requisições sobre uma instância compartilhada, usando transporte simulado, teve 0 erros e nenhuma mistura de respostas. Hoje o ATS já compartilha uma instância entre 8 threads em produção. Ressalva: a página da documentação descreve versões recentes (0.7.x); a fixada é a 0.6.0, e a verificação dela é a do código e do teste. Valor padrão de timeout por operação HTTP: 10 s.
- **Tratamento de erros**: `RuntimeError` e `ValueError` das portas mantêm a semântica atual. As avaliações Jev continuam capturadas por tarefa e viram `INDISPONIVEL`. As demais falhas cancelam as pendentes e sobem o mesmo erro de hoje.
- **Limite de taxa**: o semáforo global do executor limita chamadas simultâneas por processo, somando requisições concorrentes de vários usuários. Excedido o teto, as tarefas esperam na fila, nunca falham por isso.

## Abordagem de Testes

### Testes Unidade

Seguindo TDD (teste vermelho antes de cada componente):

- **Executor**: preserva a ordem; relança a primeira exceção e cancela as não iniciadas; respeita o teto (contador atômico de concorrência nunca passa do limite); `ExecutorSequencial` equivale ao laço atual.
- **Cache** (relógio e delegado falsos): `miss` depois `hit`; expiração por TTL; descarte pelo limite; falha não é guardada e a tentativa seguinte chama o delegado; **chamada única** sob concorrência (N threads, delegado chamado 1 vez); chaves diferentes não colidem; hash em vez de texto no log.
- **`AdaptarCurriculoParaVaga`**: com `ExecutorSequencial`, saída idêntica à atual (todos os testes existentes passam sem edição); com o executor em threads e fakes que esperam uns aos outros (barreira), prova que seções e experiências rodam juntas; falha de experiência propaga o erro; falha de avaliação vira `INDISPONIVEL`; ordem das experiências e seções preservada.
- **Sugestões em lotes**: união de lotes sem duplicar nem perder requisito; lote 0 = comportamento atual; falha de um lote falha o conjunto (mesmo erro de hoje).
- **`PreAnalisarVaga`**: aquece o cache; descrição vazia gera erro de validação; falha do analisador não vaza.
- **Frontend (Vitest)**: pré-análise chamada uma vez por vaga carregada, erro ignorado, adaptação não depende dela. E2E existentes não mudam.

### Testes de Serviço

- Router: `POST /v1/vagas/pre-analises` com `202`, `422`, `429`, sem sessão (`401`) e proteção CSRF, no padrão de `test_routers.py`.
- Verificação manual com chaves reais: rodar o fluxo antes e depois e comparar as linhas `jobsync.medicao` com a tabela do PRD.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. **Fase 1: cache e clientes** (maior retorno, menor risco). Decorator, singletons de processo e timeouts. Elimina os 59 s do ATS e qualquer reanálise.
2. **Fase 2: spike da análise de 55 s** (prazo: 1 dia, em paralelo à fase 3). Script fora do código de produção compara esforço de raciocínio, tamanho do prompt e da saída e modelos, em 3 vagas reais. Saída: tabela de tempo e de qualidade (requisitos extraídos iguais aos atuais) e uma decisão registrada neste documento.
3. **Fase 3: executor e paralelização da adaptação.** Porta e adapter primeiro, depois as ondas no serviço.
4. **Fase 4: pré-análise** (endpoint, caso de uso e frontend). Depende do cache e da chamada única da fase 1.
5. **Fase 5: sugestões em lotes** (lotes de 7 requisitos, só acima de 8 requisitos faltantes). Entra em produção depois da comparação lado a lado descrita em Decisões Principais.

Cada fase termina com a suíte verde, import-linter verde e comparação dos logs de medição.

### Dependências Técnicas

- Respostas às questões em aberto do PRD, principalmente limites de taxa (OpenAI e Jev) e metas. Decididos: cache de 20 minutos e teto de 6 chamadas simultâneas.
- Chaves reais da OpenAI e do Jev para o spike e para a validação manual.

## Monitoramento e Observabilidade

- Segue o logger `jobsync.medicao`, nível `INFO`. Acrescenta `cache=hit|miss|espera` na análise da vaga, `lote=i/n` nas sugestões e o nome da thread no formato do log, para distinguir tarefas simultâneas.
- A configuração de logging passa a ser central (`entrypoints/api/main.py`) em vez de efeito colateral do `logging.basicConfig` do serviço de adaptação.
- Indicadores a acompanhar: `adaptar_curriculo` e `analisar_ats_vaga` (duração total), proporção de `hit`, tempo na fila do semáforo, erros por etapa.
- Nenhum registro contém texto do candidato, da vaga ou mensagem de erro (testes garantem).

## Considerações Técnicas

### Decisões Principais

- **Decorator para o cache**: não altera o analisador nem o domínio e atende RF1 a RF4. Alternativa rejeitada: cache dentro do `JobDescriptionAnalyzerClient`, que misturaria duas responsabilidades.
- **Porta `ExecutorDeTarefas`**: o serviço não conhece threads (inversão de dependência) e os testes usam o executor sequencial. Alternativa rejeitada: `ThreadPoolExecutor` direto no serviço, mais simples, mas com teste e semântica de erro mais difíceis.
- **Threads e não `asyncio`**: o código e os SDKs são síncronos, os endpoints são `def` e o projeto já usa `ThreadPoolExecutor`. Migrar para async seria uma reescrita sem ganho para chamadas de rede.
- **Teto global (semáforo) e não pool por requisição**: evita multiplicar chamadas com vários usuários e protege contra limites de taxa.
- **Avaliações Jev em onda própria**, sem encadear com a experiência: o ganho do encadeamento seria ~0,3 s e exigiria provar que `com_skills_nas_competencias` não altera as experiências (hoje só toca `competencias`).
- **Sugestões em lotes (decidido a partir do código).** Em `GerarSugestoesAtsClient.gerar_separadas` há uma chamada só, com todos os requisitos faltantes no prompt (21 em 24 s). O prompt já pede que cada requisito apareça em exatamente uma lista, sem depender dos outros, então dividir os requisitos em grupos e concatenar as respostas na ordem original é seguro. Decisão: lotes de 7, só quando há mais de 8 requisitos; abaixo disso uma chamada, porque o ganho não compensa o custo. Trade-offs: o currículo e a vaga são reenviados em cada lote (tokens de entrada multiplicados pelo número de lotes) e o modelo deixa de ver os outros requisitos ao redigir (por exemplo, alternativas como "Terraform ou CloudFormation" podem cair em lotes diferentes; mitigação: agrupar requisitos do mesmo grupo no mesmo lote). Que o tempo é proporcional ao tamanho da saída é hipótese, a confirmar medindo um lote de 7 sozinho. Validação antes de ligar: mesmas entradas com e sem lote, cada requisito faltante exatamente uma vez, mesma contagem de ajustes e lacunas, leitura lado a lado.
- **Pré-análise em segundo plano com `202`**: evita bloquear a tela; a chamada única do cache garante que a adaptação não repita a análise em andamento.

### Riscos Conhecidos

- **Limite de taxa (429) da OpenAI com mais paralelismo.** Mitigação: teto configurável, retries do SDK, valor inicial baixo.
- **Cache por processo e vários workers.** Cada processo teria o seu. Mitigação: hoje há um processo; cache compartilhado fica fora de escopo.
- **Custo por abuso da pré-análise.** Mitigação: autenticação e limite por pessoa.
- **Sugestões em lotes podem repetir ou fragmentar o texto e multiplicam os tokens de entrada.** Mitigação: só acima de 8 requisitos, atrás de configuração, com validação lado a lado.
- **A análise de 55 s pode não ter correção simples.** Se o spike não achar ganho, o piso da primeira adaptação fica em ~71 s, e a meta de 75 s só se sustenta se a análise ficar no caminho crítico.
- **Resultado não determinístico da IA**: o paralelismo não muda o conteúdo (cada chamada é independente), mas os testes de regressão comparam estrutura e ordem, não texto exato.

### Conformidade com Padrões

Regras em `.windsurf/rules` aplicáveis:

- `code-design-standards.md`: camadas `domain`/`service_layer`/`adapters`; Service sem importar outro Service (a pré-análise recebe a porta do analisador, não outro serviço); injeção por construtor; DTOs e Validator por caso de uso; `shared_kernel` só para o que mais de um domínio usa (executor e medição).
- `back-end-general-rules.md` e `general-rules.md`: nomenclatura em português, métodos `executar`.
- `testing-rules.md`: TDD e testes de unidade por componente.
- `AGENTS.md`: mudanças restritas ao pedido, verificar o pacote de classes reutilizadas, PR em rascunho por padrão.

Desvios: o executor em `shared_kernel/domain` usa `Protocol` e `threading` só no adapter; o domínio fica sem infraestrutura. `medicao_de_etapa.py` (PR 83) está em `shared_kernel/domain` e usa `logging`, tolerado como os serviços já fazem. Sem outros desvios.

### Arquivos relevantes e dependentes

- `src/jobsync/curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`
- `src/jobsync/curriculo/service_layer/analisar_ats_vaga/service.py`
- `src/jobsync/curriculo/adapters/gerar_sugestoes_ats_client.py`
- `src/jobsync/curriculo/adapters/ajustador_texto_client.py`, `ajustador_experiencia_openai_client.py`
- `src/jobsync/vaga/adapters/job_description_analyzer_client.py`
- `src/jobsync/ats_score/adapters/avaliador_de_evidencia_jev_client.py`
- `src/jobsync/shared_kernel/adapters/cliente_openai_client.py`, `cliente_jev_client.py`
- `src/jobsync/shared_kernel/domain/medicao_de_etapa.py`
- `src/jobsync/entrypoints/api/dependencies.py`, `routers/vaga_router.py`, `main.py`
- `frontend/src/features/ajustar-vaga/AjustarVagaPage.tsx`, `use-ajustar-vaga.ts`, `frontend/src/api/`
- Testes: `tests/curriculo/`, `tests/vaga/`, `tests/shared_kernel/`, `tests/ats_score/`, `tests/entrypoints/api/test_routers.py`
