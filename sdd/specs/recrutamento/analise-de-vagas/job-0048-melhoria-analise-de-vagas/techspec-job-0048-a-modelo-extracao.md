# Especificação Técnica A: Modelo e extração de requisitos (JOB-0048)

PRD: `prd-job-0048.md` (requisitos 1 a 9, 24 e persistência). Série: A (esta), B (ATS), C (anúncio, Jev e base), D (idioma), E (geração). A é a base das demais.

## Resumo Executivo

O `RequisitoTecnico` ganha importância, profundidade, anos, versão, grupo de alternativas, trecho de origem, barreira e o marcador de requisito descritivo. A extração continua no GPT, que passa a devolver esses dados brutos (seção do anúncio, termo de nível, trecho). A **decisão de importância sai do GPT**: um Domain Service puro aplica as regras dos casos 001 a 008 e, quando o anúncio não declara seções, o Jev (pergunta Choice) classifica. O texto da vaga é limpo antes da extração (links de rastreamento, bullets vazios, emojis).

Esta spec também estende o `ClienteJev` com perguntas Choice e Noul (usadas por B, C e D) e persiste a análise na própria vaga, junto da descrição, com exclusão manual pelo usuário.

Decisões do autor aplicadas: campos aditivos no contrato (sistema ainda não está em produção), valores padrão na leitura de dados antigos (sem migração de JSON), Jev como padrão de classificação, catálogo estático, análise guardada na vaga.

## Arquitetura do Sistema

### Visão Geral dos Componentes

| Componente | Camada | Situação |
|---|---|---|
| `RequisitoTecnico`, `AnaliseVaga`, enums `ImportanciaRequisito`, `ProfundidadeExigida`, `Senioridade`, VO `VersaoExigida` | `vaga/domain/analise_vaga.py` | Modificado |
| `DefinirImportanciaDoRequisito` (Domain Service) | `vaga/domain/` | Novo |
| `LimpadorDeTextoDeVaga` (Domain Service) | `vaga/domain/` | Novo |
| `ClassificadorDeImportanciaPort` | `vaga/domain/` | Novo |
| `ClassificadorDeImportanciaJevClient` | `vaga/adapters/` | Novo |
| `JobDescriptionAnalyzerClient` (prompt e parser) | `vaga/adapters/` | Modificado |
| `ClienteJev` (Choice e Noul) | `shared_kernel/adapters/cliente_jev_client.py` | Modificado |
| `Vaga.analise_vaga`, `VagaRepository` (+ impl e fake) | `vaga/domain`, `vaga/adapters` | Modificado |
| `serializador_analise.py` | `vaga/adapters/` (movido de `curriculo_adaptado`) | Movido |
| `AnalisarVagaCapturada`, `ExcluirVagaCapturada` | `vaga/service_layer/` | Novo |
| `RequisitoTecnicoSchema`, `AnaliseVagaSchema`, rotas de análise e exclusão | `entrypoints/api` | Modificado |
| Migração `0006_vaga_analise.sql` | `shared_kernel/adapters/persistence/migracoes` | Nova |

Fluxo: texto da vaga, `LimpadorDeTextoDeVaga`, GPT (requisitos brutos), `DefinirImportanciaDoRequisito` (regras; Jev só para itens sem seção declarada), `AnaliseVaga` completa, persistida em `vaga.analise_json`.

## Design de Implementação

### Interfaces Principais

```python
class ImportanciaRequisito(Enum):
    OBRIGATORIO = auto(); ESPERADO = auto(); DESEJAVEL = auto(); CONTEXTO = auto()

@dataclass(frozen=True)
class RequisitoTecnico:                       # novos campos, todos com padrão
    importancia: ImportanciaRequisito = ImportanciaRequisito.ESPERADO
    importancia_incerta: bool = True
    profundidade: ProfundidadeExigida | None = None   # NOCOES|BASICO|SOLIDO|AVANCADO
    anos_minimos: int | None = None
    versao: VersaoExigida | None = None              # valor e ou_superior
    grupo: str | None = None
    grupo_aberto: bool = False                       # lista de exemplos ("como", "ou similares")
    trecho_origem: str | None = None
    barreira: bool = False
    descritivo: bool = False                         # sem nome de tecnologia

class ClassificadorDeImportanciaPort(ABC):
    def classificar(self, pedidos: Sequence[PedidoDeImportancia]) -> tuple[ImportanciaClassificada, ...]: ...
```

`ClienteJev` ganha `avaliar_escolhas(estado, perguntas)` e `avaliar_nouls(estado, perguntas)`, ao lado do `avaliar_scores`. Os novos tipos (`PerguntaEscolha`, `RespostaEscolhaJev` com escolha, probabilidades e confiança; `PerguntaNoul` com critérios verdadeiro e falso) seguem o estilo de `PerguntaScore`, e a resposta crua do SDK fica isolada em `_mapear_*`.

### Regras de `DefinirImportanciaDoRequisito` (ordem de aplicação)

1. **Seção declarada prevalece:** requisitos viram obrigatório; desejável, diferencial e "advantageous" viram desejável; responsabilidades e empresa viram contexto.
2. **Termo de nível rebaixa um degrau** ("noções", "conhecimento básico", "preferably" na opção preferida). "Familiaridade", "bom conhecimento", "strong" e "in-depth" não rebaixam; "strong" e "in-depth" fixam a profundidade em sólido.
3. **Item em duas seções** (responsabilidades e diferenciais) vira esperado.
4. **Soft skill** é esperada, e obrigatória só se `declarado_obrigatorio` for verdadeiro.
5. **Barreira:** idioma com `declarado_obrigatorio` expresso ("mandatory") ou categoria SETOR obrigatória.
6. **Sem seção declarada:** pergunta Choice ao Jev (quatro níveis, critérios dos casos); confiança abaixo do limiar ou Jev indisponível resultam em esperado com `importancia_incerta`.
7. **Idioma implícito:** anúncio em inglês sem citar idioma gera um requisito `IMPLICITO` de inglês, esperado.

### Modelos de Dados

O GPT devolve, por requisito: `nome`, `nome_canonico`, `categoria` (ampliada com `BANCO_DE_DADOS`, `IDIOMA`, `FORMACAO`, `CERTIFICACAO`, `SOFT_SKILL`, `SETOR`), `tipo`, `origem`, `trecho`, `secao_declarada`, `termo_de_nivel`, `anos_minimos`, `versao`, `grupo`, `grupo_aberto`, `declarado_obrigatorio`, `descritivo`. A resposta também traz a `senioridade` da vaga. `AnaliseVaga` ganha `senioridade: Senioridade | None`.

Persistência: `0006_vaga_analise.sql` acrescenta `analise_json JSONB` e `analisada_em TIMESTAMPTZ` à tabela `vaga`. `analise_de_json` lê os campos novos com `.get` e os valores padrão acima, então dados antigos (inclusive em `curriculo_adaptado.analise_vaga_json`) continuam legíveis, sem migração de conteúdo.

### Endpoints de API

| Rota | Descrição |
|---|---|
| `POST /v1/vagas/{vaga_id}/analises` | Analisa e guarda a análise na vaga (201) |
| `GET /v1/vagas/{vaga_id}/analises` | Devolve a análise guardada (200 ou 404) |
| `DELETE /v1/vagas/{vaga_id}` | Exclui a vaga, a descrição e a análise (204) |

O padrão de nomes segue `/vagas/avaliacoes` e `/vagas/extracoes`. Erros usam `ProblemaResponse`. A vaga deve pertencer ao perfil autenticado. `RequisitoTecnicoSchema` e `AnaliseVagaSchema` recebem os campos novos como opcionais (o cliente já reenvia a análise nos pedidos de sugestão, então campos opcionais não quebram o reenvio).

## Pontos de Integração

- **GPT** (`ClienteOpenAI`): prompt estendido; resposta inválida continua levantando `ValueError`.
- **Jev**: perguntas Choice por requisito sem seção declarada, em uma requisição por vaga (o Jev avalia as perguntas em paralelo contra o mesmo estado). Sem `TYPESAFE_API_KEY`, o classificador devolve esperado e incerto, sem falhar.
- Não há retenção automática de vagas. O usuário exclui manualmente; um limite por plano fica para o futuro.

## Abordagem de Testes

### Testes Unidade

- `TestDefinirImportanciaDoRequisito`: uma tabela de casos por regra, extraída dos gabaritos (por exemplo, "noções de TypeScript" em Hard Skills vira esperado; "Docker e nuvem" no fim da lista vira desejável).
- `TestLimpadorDeTextoDeVaga`: remove URL de rastreamento em markdown, bullets vazios, emojis; preserva o texto de requisitos.
- `TestJobDescriptionAnalyzerClient`: o parser aceita respostas antigas e novas (campos ausentes assumem o padrão); rejeita enumerações desconhecidas.
- `TestClassificadorDeImportanciaJevClient` e `TestClienteJev`: cliente fake; mocks só de `unittest.mock`, como a regra de testes pede.
- `TestSerializadorAnalise`: ida e volta com e sem campos novos.
- Roteador: `POST` e `GET` de análise, `DELETE`, perfil alheio (404), sem chave do Jev.

### Testes de Serviço

Caso de uso `AnalisarVagaCapturada` com repositório fake, e teste de migração com o executor existente de migrações.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Enums, VOs e campos novos em `analise_vaga.py`, com serializador e padrões (TDD, sem mudar comportamento).
2. `LimpadorDeTextoDeVaga` e `DefinirImportanciaDoRequisito`.
3. `ClienteJev` com Choice e Noul, e o classificador.
4. Prompt e parser do GPT.
5. Migração, repositório, casos de uso, schemas e rotas.

### Dependências Técnicas

- O SDK `typesafe-sdk` não estava instalado no ambiente desta sessão. O formato da resposta precisa ser confirmado (ver riscos).

## Monitoramento e Observabilidade

Logs `INFO` na análise (vaga, total de requisitos, quantos com importância incerta, uso do Jev). `WARNING` quando o Jev está indisponível e a classificação caiu para o padrão. Nunca registrar o texto da vaga.

## Considerações Técnicas

### Decisões Principais

- **Importância fora do GPT:** o GPT extrai fatos (seção, termo de nível, trecho); regras puras decidem. Fica auditável e testável, e os casos de referência viram testes.
- **Padrão "esperado e incerto"** para dados antigos ou sem classificação: evita eliminar o candidato por engano. Alternativa rejeitada: padrão obrigatório, que reproduziria o comportamento atual de tratar tudo como eliminatório.
- **Análise guardada na vaga** e não só no currículo adaptado, para reutilizar entre ATS, descoberta e geração e evitar nova chamada ao GPT.

### Riscos Conhecidos

- O código atual lê `resposta.scores`; a documentação do SDK mostra `resposta.answers[...]`. Isolar em `_mapear_*` e validar com a chave real antes de concluir.
- O GPT pode errar `secao_declarada` em anúncios sem títulos. Mitigação: a regra 6 e os testes dos casos 002 e 006.
- Mudar `AnaliseVaga` afeta cinco consumidores da geração, tratados na spec E; os padrões preservam o comportamento até lá.

### Conformidade com Padrões

`code-design-standards` (domain puro, ports e adapters, service com DTO e validator), `back-end-general-rules` (rotas no plural, `ProblemaResponse`, contrato só alterado por pedido explícito, aqui aditivo), `testing-rules`, `general-rules`, contratos do `import-linter` (`setup.cfg`: sem ciclos entre domínios, domain não importa camadas superiores) e `AGENTS.md`.

### Questões em Aberto

1. A análise guardada na vaga vale só para vagas capturadas. A tela "Ajustar para uma vaga", com descrição colada, continua guardando a análise no currículo adaptado. Está certo?
2. A exclusão da vaga não existe hoje. A rota `DELETE` foi incluída por causa da decisão de exclusão manual. Confirmar.

### Arquivos relevantes e dependentes

`vaga/domain/analise_vaga.py`, `vaga/domain/vaga.py`, `vaga/domain/vaga_repository.py`, `vaga/adapters/job_description_analyzer_client.py`, `vaga/adapters/vaga_repository_impl.py`, `vaga/adapters/vaga_repository_fake.py`, `curriculo_adaptado/adapters/serializador_conteudo.py`, `shared_kernel/adapters/cliente_jev_client.py`, `entrypoints/api/schemas/vaga.py`, `entrypoints/api/routers/vaga_router.py`, `entrypoints/api/dependencies.py`, `shared_kernel/adapters/persistence/migracoes/`, `setup.cfg`.
