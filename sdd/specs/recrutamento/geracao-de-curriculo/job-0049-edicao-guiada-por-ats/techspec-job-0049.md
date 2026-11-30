# Especificação Técnica (JOB-0049): Edição guiada por ATS

PRD: [prd-job-0049.md](prd-job-0049.md). Status: Rascunho.

## Resumo Executivo

O ATS passa a avaliar o currículo adaptado ainda em edição. O front envia o rascunho no corpo de `POST /v1/curriculos/{id}/analises-ats` (campo opcional novo), e nada é salvo antes da confirmação. A saída ganha uma lista estruturada de **achados** (`AchadoAts`), gerada na mesma chamada de IA que hoje produz `ajustes_de_redacao` e `lacunas`. Cada achado traz destino, tipo de evidência e experiência alvo.

O fluxo **Elucidar e melhorar** vira dois sub-recursos novos, no padrão de `/curriculos/lacunas` (JOB-0043): um gera as perguntas de um achado e outro redige o texto a partir da resposta. A gravação no perfil usa um campo novo no agregado `PerfilEstruturado` e métodos imutáveis no estilo de `com_conquista_na_experiencia`. No front, a etapa de perguntas antes da geração sai de `FluxoAjustarVaga`, e a tela de revisão ganha o painel do ATS e o botão por seção.

## Arquitetura do Sistema

### Visão Geral dos Componentes

**Back-end (`src/jobsync`), novos:**

- `curriculo/domain/achado_ats.py`: value object `AchadoAts` e enums `DestinoDoConteudo`, `TipoDeEvidencia`.
- `curriculo/domain/elucidacao.py`: `PerguntaDeElucidacao`, `RespostaDoCandidato`, `ItemElucidado` e as regras de limite, repetição e número inventado.
- `curriculo/domain/gerador_de_perguntas_de_elucidacao_port.py` e `redator_de_elucidacao_port.py`: portas de IA.
- `curriculo/service_layer/gerar_perguntas_de_elucidacao/` e `redigir_elucidacao/`: casos de uso (`service.py`, `dtos.py`, `validator.py`).
- `curriculo/adapters/gerador_de_perguntas_de_elucidacao_openai_client.py` e `redator_de_elucidacao_openai_client.py`. Os testes usam fakes das portas, como nas demais portas de IA do projeto.
- `perfil_estruturado/service_layer/aplicar_elucidacao_no_perfil/`: grava os itens aprovados na experiência do perfil.

**Back-end, modificados:**

- `curriculo/domain/sugestoes_ats.py`: `SugestoesAts` ganha `achados: tuple[AchadoAts, ...] = ()`.
- `curriculo/adapters/gerar_sugestoes_ats_client.py`: `gerar_separadas` preenche `achados`.
- `curriculo/service_layer/analisar_ats_vaga/{dtos,service}.py`: propaga `achados`.
- `perfil_estruturado/domain/perfil_estruturado.py`: campo `gravar_elucidacoes_no_perfil` e métodos `com_responsabilidade_na_experiencia`, `com_skill_na_experiencia`, `com_contexto_na_experiencia`.
- `perfil_estruturado/adapters/perfil_estruturado_repository_impl.py` e `_fake.py`: persistem o campo, com padrão `True` para perfis já salvos.
- `entrypoints/api/schemas/curriculo.py`, `routers/curriculo_router.py`, `dependencies.py`: contratos e composição.
- `entrypoints/api/curriculo_pre_montado.py`: nova fonte "currículo em edição".

**Front-end (`frontend/src`), novos:**

- `features/ajustar-vaga/PainelAts.tsx`: nota, variação e achados.
- `features/ajustar-vaga/ElucidarEMelhorar.tsx`: botão e diálogo de perguntas, texto e aplicação.
- `features/ajustar-vaga/use-ats-do-rascunho.ts` e `use-elucidacao.ts`: hooks (react-query).

**Front-end, modificados:**

- `AjustarVagaPage.tsx`: `gerarCurriculo` vai direto a `iniciarGeracao`, sem `lacunas.mutate`.
- `RevisaoCurriculoAdaptado.tsx`: monta o painel e o botão no resumo, em cada experiência e nas competências.
- `api/http-api-client.ts`: três métodos novos e o campo novo em `analisarAts`.
- Tela de perfil: toggle de gravação.

**Fluxo de dados:** a revisão envia `formularioParaRascunho(valores)` e a vaga ao ATS. O back monta o `Curriculo`, calcula a nota (JOB-0048) e devolve nota e achados. O botão envia o achado ao gerador de perguntas e depois a resposta ao redator. O candidato edita e aprova, e o front atualiza o formulário. Se a configuração do perfil estiver ligada, o front chama a aplicação no perfil. O ATS é reavaliado pelo gatilho do hook.

## Design de Implementação

### Interfaces Principais

```python
class GeradorDePerguntasDeElucidacaoPort(ABC):
    @abstractmethod
    def gerar(self, achado: AchadoAts, experiencia: Experiencia | None, vaga: ContextoVaga) -> tuple[PerguntaDeElucidacao, ...]: ...

class RedatorDeElucidacaoPort(ABC):
    @abstractmethod
    def redigir(self, achado: AchadoAts, respostas: tuple[RespostaDoCandidato, ...], idioma: str) -> tuple[ItemElucidado, ...]: ...
```

`PerfilEstruturado.com_responsabilidade_na_experiencia(indice, texto)`, `com_skill_na_experiencia(indice, skill)` e `com_contexto_na_experiencia(indice, texto)` devolvem um perfil novo, no padrão de `com_conquista_na_experiencia`. `com_skill_na_experiencia` ignora repetição por `chave_de_tecnologia`.

### Modelos de Dados

```python
class DestinoDoConteudo(Enum): CONQUISTA, RESPONSABILIDADE, CONTEXTO, SKILL
class TipoDeEvidencia(Enum): RESULTADO, USO

@dataclass(frozen=True)
class AchadoAts:
    requisito: str
    lacuna_real: bool                     # False = ajuste de redação (JOB-0048)
    destino: DestinoDoConteudo
    tipo_evidencia: TipoDeEvidencia
    indice_experiencia: int | None        # posição no currículo enviado
```

- `ItemElucidado(destino, texto)`: uma resposta pode gerar vários itens (requisito 15 do PRD).
- `PerguntaDeElucidacao(texto, obrigatoria)`: a pergunta de conquista mensurável é sempre `obrigatoria=False`.
- `PerfilEstruturado.gravar_elucidacoes_no_perfil: bool = True`.

**Regras de normalização, no domínio e testáveis sem IA:**

- Destino desconhecido vira `RESPONSABILIDADE`.
- Índice fora do intervalo vira `None`.
- O destino `SKILL` exige que o texto seja uma tecnologia, não uma frase.

**Guarda de veracidade (PRD 14), em código:** o redator só pode devolver números que apareçam na resposta do candidato ou no texto original da experiência. Um item com número alheio a essas fontes é descartado e registrado em log. O prompt também proíbe inventar, mas a garantia vem da checagem em código.

**Skills (PRD 17):** o serviço compara as tecnologias citadas na resposta com as skills da experiência por `chave_de_tecnologia` e devolve só as ausentes como itens `SKILL` propostos.

### Endpoints de API

Todos sob `/v1`, seguindo o padrão de `/curriculos/lacunas`.

| Método e caminho | Mudança |
|---|---|
| `POST /curriculos/{id}/analises-ats` | **Aditiva.** Request: campo opcional `curriculo_em_edicao` (mesmo schema do rascunho aprovado em `POST /curriculos-revisados`; verificar o nome na implementação). Response: novo campo `achados`. Campos existentes não mudam. |
| `POST /curriculos/elucidacoes` | Novo. Recebe achado, experiência (se houver) e contexto da vaga. Devolve as perguntas. |
| `POST /curriculos/elucidacoes/rascunhos` | Novo. Recebe achado, respostas e idioma. Devolve os `ItemElucidado`. |
| Gravação no perfil | Novo, no mesmo recurso e padrão do endpoint que hoje grava conquistas (`adicionarConquistaAExperiencia`). Recebe índice da experiência e itens aprovados. Respeita `gravar_elucidacoes_no_perfil`. |
| Perfil estruturado (`PUT`/`GET` existente) | O corpo e a resposta ganham `gravar_elucidacoes_no_perfil`, opcional, padrão `True`. |

`curriculo_em_edicao` é mutuamente exclusivo com `pdf_base64` e `curriculo_adaptado_id`, e a violação devolve 422 pela validação do schema. O `perfil_identificador` não é necessário com essa fonte, porque nada é buscado: o rascunho já traz todo o conteúdo. O campo `idioma_alvo` (padrão `pt`) define os rótulos dos blocos de cada experiência.

## Pontos de Integração

- **OpenAI (`ClienteOpenAI`):** dois adapters novos, com idioma de saída igual ao do currículo. Falha ou formato inesperado da IA vira `SugestaoIAIndisponivel` (502), como nas demais sugestões, e o front mantém a edição (PRD, casos extremos).
- **ATS (JOB-0048):** o cálculo da nota não muda. Só a geração de sugestões produz `achados`. Se a IA falhar, `achados` fica vazio e `ajustes_de_redacao` e `lacunas` continuam, como hoje.
- **Anonimização:** os adapters novos reutilizam o mesmo passo que o identificador de lacunas aplica antes do envio. Verificar o componente na implementação.

## Abordagem de Testes

### Testes Unidade

Segue `testing-rules.md`: classes `TestX`, sem comentários e blocos AAA separados. Mocks só para IA.

- `TestAchadoAts`: normalização de destino e índice.
- `TestPerfilEstruturado`: os três métodos novos, a não duplicação de skill, o índice inválido (`ExperienciaNaoEncontrada`) e o padrão do campo.
- `TestGerarPerguntasDeElucidacao`: pergunta de métrica opcional só em `RESPONSABILIDADE`.
- `TestRedigirElucidacao`: a guarda de números descarta item com número não informado, e skill nova só aparece se ausente.
- `TestAplicarElucidacaoNoPerfil`: com a configuração desligada, o perfil não muda.
- `TestAnalisarAtsVaga`: propaga os achados.
- Routers com fakes de repositório e de IA: `curriculo_em_edicao` válido, exclusividade entre fontes (422) e compatibilidade do contrato antigo.
- Front (Vitest e Testing Library): `PainelAts` com nota nula (inconclusiva), variação de nota, `ElucidarEMelhorar` (destino editável, descarte por item), `use-ats-do-rascunho` (debounce, descarta resposta atrasada) e `AjustarVagaPage` sem a etapa de perguntas.

### Testes de Serviço

- E2E (Playwright): link, edição aberta com nota, elucidar uma experiência, aplicar e ver o aviso de nota desatualizada, com IA fake.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Domínio: `AchadoAts`, enums e `SugestoesAts.achados` (base de tudo, sem I/O).
2. `GerarSugestoesAtsClient` e propagação por `AnalisarAtsVaga`.
3. Fonte `curriculo_em_edicao` no router e nos schemas. Daqui o front já recebe nota sobre o rascunho.
4. Campo e métodos em `PerfilEstruturado`, repositório e endpoint de gravação.
5. Perguntas e redação de elucidação (portas, serviços, adapters e endpoints).
6. Front: retirar a etapa de perguntas, `use-ats-do-rascunho` e `PainelAts`.
7. Front: `ElucidarEMelhorar` no resumo, nas experiências e nas competências.
8. Front: toggle no perfil. E2E.

### Dependências Técnicas

JOB-0048 concluída para ATS ponderado e `avaliacoes`. JOB-0045 para os campos da experiência. Nenhuma infraestrutura nova.

## Monitoramento e Observabilidade

Usar o logging padrão do projeto, sem dados pessoais nem texto do currículo.

- `info`: nota, quantidade de achados por destino e latência da análise do ATS.
- `info`: perguntas geradas e itens redigidos por chamada.
- `warning`: item descartado pela guarda de números, e falha de IA com a entrada vazia devolvida.
- A variação de nota por aplicação (antes e depois) vai em log estruturado, para avaliar a utilidade do fluxo na avaliação manual do PRD.

## Considerações Técnicas

### Decisões Principais

1. **Rascunho enviado pelo front** (e não persistido): mantém a decisão da JOB-0033 de só salvar na confirmação. O custo é um payload maior por análise. Alternativa rejeitada: salvar ao gerar, que cria currículos nunca confirmados.
2. **Achados na mesma análise:** sem chamada de IA extra, e o destino já chega com a nota. Alternativa rejeitada: classificar no clique, que adiciona latência e custo por clique.
3. **Campo no agregado do perfil:** um valor por perfil. Preferência separada seria YAGNI hoje.
4. **Dois sub-recursos:** a pergunta e a resposta do usuário ocorrem em momentos diferentes.
5. **Guarda de números em código:** o prompt sozinho não garante o requisito de veracidade.
6. **Reavaliação só sob pedido:** a análise roda ao abrir a edição e depois apenas pelo botão "Reavaliar", sem atraso, com uma requisição em voo e um pedido feito nesse intervalo refazendo a análise com o texto mais novo. Aplicar uma melhoria marca a nota como desatualizada (a análise atual ainda é a anterior à alteração), e o painel avisa. *Revisado depois da primeira versão, que reavaliava ao aplicar e ao sair de um campo com atraso de 800 ms: o custo e a espera a cada alteração atrapalhavam a edição.*
7. **Endpoints de perguntas anteriores:** `/curriculos/lacunas` e `/curriculos/lacunas/conquista-rascunho` permanecem no back, sem uso pelo front. A remoção fica para uma task própria, porque mudar contrato exige pedido explícito.

### Riscos Conhecidos

- **Custo e latência do ATS por reavaliação:** mitigado por a reavaliação ser só sob pedido. Não há medição. Avaliar um limitador por usuário como o de `ExtrairDadosVaga` (`_consumir_limite`) se o consumo for alto.
- **Qualidade do destino sugerido:** a fronteira entre conquista e responsabilidade é heurística. Por isso o destino é editável e a taxa de troca é observada em log.
- **Índice de experiência desatualizado:** se o candidato reordenar ou apagar experiências entre a análise e o clique, o índice aponta para a experiência errada. Mitigação: reavaliar antes de abrir o diálogo se o formulário mudou desde a última análise.
- **Registros antigos de perfil:** garantir o padrão `True` na leitura, sem exigir migração manual.

### Conformidade com Padrões

- `.windsurf/rules/code-design-standards.md`: camadas `domain`, `service_layer` e `adapters` por contexto. `curriculo` não importa o modelo de `perfil_estruturado`. A orquestração entre os dois fica no router e em `dependencies.py`, como já ocorre com conquistas.
- `.windsurf/rules/back-end-general-rules.md`: recursos no plural e padrão de `/curriculos/lacunas`, com Pydantic. **Desvio documentado:** a regra pede não alterar contratos sem pedido explícito. Aqui os campos novos são opcionais e aditivos, e o comportamento antigo é preservado e coberto por teste.
- `.windsurf/rules/testing-rules.md` e TDD de `general-rules.md`: teste primeiro, por tarefa.
- `AGENTS.md`: KISS e YAGNI nas decisões 3 e 7, Tell Don't Ask nos métodos `com_*` do agregado.

### Arquivos relevantes e dependentes

- `src/jobsync/curriculo/service_layer/analisar_ats_vaga/{service,dtos}.py`
- `src/jobsync/curriculo/domain/{sugestoes_ats,gerar_sugestoes_ats_port}.py`
- `src/jobsync/curriculo/adapters/{gerar_sugestoes_ats_client,redator_conquista_openai_client,identificador_lacunas_openai_client}.py`
- `src/jobsync/ats_score/domain/{resultado_ats_score,avaliacao_requisito}.py`
- `src/jobsync/perfil_estruturado/domain/perfil_estruturado.py`
- `src/jobsync/perfil_estruturado/adapters/perfil_estruturado_repository_{impl,fake}.py`
- `src/jobsync/perfil_estruturado/service_layer/adicionar_conquista_a_experiencia/`
- `src/jobsync/entrypoints/api/{curriculo_pre_montado,dependencies}.py`
- `src/jobsync/entrypoints/api/routers/curriculo_router.py` e `schemas/curriculo.py`
- `frontend/src/features/ajustar-vaga/{AjustarVagaPage,RevisaoCurriculoAdaptado,AnaliseAtsResultado,PerguntasSobreAVaga,SugestaoExperienciaAdaptada,use-perguntas-da-vaga}.tsx|ts`
- `frontend/src/shared/formulario-curriculo/{SugestaoIA,use-sugestoes}`
- `frontend/src/api/http-api-client.ts`

## Questões em Aberto

1. Qual é o limite aceitável de reavaliações por sessão e o custo por análise? Medir antes de decidir o limitador.
2. O endpoint de gravação no perfil deve ser um sub-recurso da experiência ou ficar junto do endpoint de conquistas existente? Decidir na implementação, depois de ler a rota atual.
3. Remover o endpoint `/curriculos/lacunas` e o caso de uso `IdentificarLacunasDaVaga`, hoje sem uso, em uma task própria?
4. Ficam mantidas as questões 1 a 3 do PRD (alcance de "colar algo novo", configuração por experiência e limite da JOB-0048), pendentes de confirmação.
