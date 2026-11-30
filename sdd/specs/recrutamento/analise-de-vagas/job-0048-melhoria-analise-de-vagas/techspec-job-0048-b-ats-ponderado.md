# Especificação Técnica B: ATS/match ponderado (JOB-0048)

PRD: `prd-job-0048.md` (requisitos 10 a 22 e restrição de dados pessoais). Depende da spec A (modelo, `ClienteJev` com Choice e Noul).

## Resumo Executivo

O `CalcularAtsScore` deixa de contar substrings e passa a avaliar cada requisito em duas etapas. A **etapa léxica** é determinística: palavra inteira, sinônimos, hierarquia, categoria e exemplo, versão e grupos "ou", com um catálogo estático versionado. A **etapa de evidência** usa o Jev: só para requisitos descritivos e para checar a profundidade, sempre sobre trechos selecionados do currículo, com anonimização prévia. A nota combina barreira e ranking, calculada em código. Anos de experiência são calculados pelas datas, nunca pelo modelo.

Decisões do autor aplicadas: Jev padrão para a busca por significado (GPT só se o estudo da spec C reprovar), catálogo estático, remoção de dados pessoais antes de qualquer envio, anos de desenvolvimento em qualquer linguagem do grupo, anos abaixo do exigido valem cobertura parcial.

## Arquitetura do Sistema

### Visão Geral dos Componentes

| Componente | Camada | Situação |
|---|---|---|
| `menciona_termo.py` (função `menciona_tecnologia` movida) | `shared_kernel/domain` | Movido |
| `catalogo_equivalencias.py` e `CatalogoDeEquivalencias` | `shared_kernel/domain` | Novo |
| `AnonimizadorDeTexto` | `shared_kernel/domain` | Novo |
| `CalcularAtsScore`, `ResultadoAtsScore`, `AvaliacaoRequisito`, `SituacaoRequisito` | `ats_score/domain` | Reescrito |
| `SelecionadorDeTrechos`, `CalculadorDeAnosDeExperiencia`, `CalculadorDeNota` | `ats_score/domain` | Novo |
| `AvaliadorDeEvidenciaPort` | `ats_score/domain` | Novo |
| `AvaliadorDeEvidenciaJevClient` | `ats_score/adapters` | Novo |
| `AnalisarAtsVaga`, `DescobrirVagasComMatch`, `CandidatarNaVagaExterna` | `service_layer` | Ajustados |
| `AnalisarAtsResponse` e `dependencies.py` | `entrypoints/api` | Ajustados |

A função `menciona_tecnologia` hoje está em `curriculo/domain/equivalencia_tecnologia.py`. `curriculo` já importa `ats_score`, então `ats_score` não pode importar `curriculo` sem criar ciclo (contrato `jobsync-no-ciclos`). Por isso a função sobe para `shared_kernel`, e o módulo antigo a reexporta.

Fluxo por requisito: (1) grupo e versão resolvidos; (2) casamento léxico pelo catálogo; (3) se descritivo, ou se a profundidade exigida for sólido e só houver citação, seleção de trechos, anonimização e consulta ao Jev; (4) situação e trecho de apoio; (5) nota.

## Design de Implementação

### Interfaces Principais

```python
class SituacaoRequisito(Enum):
    COBERTO_COM_EVIDENCIA = auto(); APENAS_CITADO = auto(); ADJACENTE = auto()
    PARCIAL = auto(); INCERTO = auto(); AUSENTE = auto()

@dataclass(frozen=True)
class AvaliacaoRequisito:
    requisito: RequisitoTecnico
    situacao: SituacaoRequisito
    trecho_de_apoio: str | None

class AvaliadorDeEvidenciaPort(ABC):
    def avaliar(self, pedidos: Sequence[PedidoDeEvidencia]) -> tuple[RespostaDeEvidencia, ...]: ...
```

`ResultadoAtsScore` mantém `nota` e `requisitos_faltantes` (derivado das avaliações ausentes, por compatibilidade) e ganha `avaliacoes`, `faixa`, `inconclusiva`, `alertas` e `anos_calculados`. Com `inconclusiva`, `nota` é `None`.

### Regras do casamento léxico

- **Palavra inteira:** "Java" não casa com "JavaScript"; "Git" não casa com "digital"; "ORM" não casa com "platforms".
- **Catálogo** (`catalogo_equivalencias.py`, módulo Python como o existente `catalogo_localizacao.py`): entradas com nome canônico, aliases em português e inglês ("Golang" e "Go", "observabilidade" e "observability"), pai (Spring Boot dentro de Spring, Java dentro de JVM) e exemplos de categoria ("banco relacional" cobre PostgreSQL e MySQL). Cada casamento informa o tipo: exato, sinônimo, hierarquia ou categoria.
- **Variação de forma:** comparação por radical para verbos e gerúndios do catálogo ("monitored" e "monitoring").
- **Versão:** tecnologia sem versão no currículo vale `PARCIAL`; versão igual ou maior satisfaz "ou superior"; versão exata diferente também vale `PARCIAL`. A versão do currículo vem de padrões como "Java 17".
- **Grupo:** um membro coberto cobre o grupo. Em grupo aberto ("como X, Y ou similares"), um item equivalente cobre.
- **Nível de ensino:** "ensino superior" é coberto por tecnólogo; "bacharelado" fica `PARCIAL`.
- **Anos:** `CalculadorDeAnosDeExperiencia` interpreta `periodo` em texto livre ("Jan 2020 - Dez 2022", "2023 - Atual"), soma meses de cargos de desenvolvimento e une períodos sobrepostos. Abaixo do exigido vale `PARCIAL`. A classificação de cargo de desenvolvimento usa uma lista de palavras do catálogo (suporte fica de fora).

### Etapa de evidência (Jev)

`SelecionadorDeTrechos` divide o currículo em linhas e blocos, pontua por sobreposição com os termos do requisito expandidos pelo catálogo e devolve os 3 melhores trechos, com limite de caracteres. `AnonimizadorDeTexto` remove e-mail, telefone, URLs e perfis sociais, e o nome do perfil quando informado. O adaptador monta uma requisição por requisito, com duas perguntas sobre o mesmo estado: **Noul** ("o trecho comprova experiência com X?") e **Score** de cinco níveis para a profundidade comprovada (nenhuma, citada, usada, com resultados, aprofundada). As requisições rodam em paralelo.

Faixas iniciais (a calibrar com a base da spec C): Noul de 0,75 ou mais é `COBERTO_COM_EVIDENCIA`; de 0,25 a 0,75 é `INCERTO` ("confirmar"); abaixo de 0,25 é `AUSENTE`. Sem trecho de apoio, nunca é coberto. Jev indisponível: requisitos descritivos ficam `INCERTO` e o resultado traz o alerta de análise parcial.

### Cálculo da nota

`CalculadorDeNota` recebe as avaliações e as importâncias. Cobertura por requisito: coberto 1, adjacente 0,7, parcial 0,5, incerto 0,5, ausente 0. Valores iniciais, calibráveis:

- Nota base = 100 × (0,70 × média dos obrigatórios + 0,20 × média dos esperados + 0,10 × média dos desejáveis). Grupos pesam uma vez.
- Barreira: requisito com `barreira` ausente limita a nota a 49. Obrigatório ausente limita a nota a 69.
- Contexto não pontua. Soft skills e idioma não declarado obrigatório viram `alertas`, fora da nota.
- Sem requisitos explícitos ou obrigatórios, `inconclusiva` é verdadeira e não há nota.

Invariante testável: acrescentar evidência nunca reduz a nota (teste metamórfico).

### Endpoints de API

`POST /v1/curriculos/{id}/analises-ats` mantém o caminho. `AnalisarAtsResponse` recebe campos aditivos: `avaliacoes` (nome, importância, situação, profundidade exigida e comprovada, trecho de apoio), `faixa`, `inconclusiva`, `alertas`, `anos_calculados`; `nota` passa a poder ser nulo. Como o sistema não está em produção, a mudança de `nota` é aceita e documentada no schema.

## Pontos de Integração

- **Jev** via `ClienteJev` (spec A). Falha ou ausência de chave: degradação descrita acima, nunca erro 500.
- **Anonimização antes de qualquer envio:** aplicada no adaptador de evidência. A extração do PDF (`ExtratorCurriculo`) precisa do nome e do contato do currículo para preencher os campos e fica como exceção, porque os envia ao GPT antes de existir qualquer dado estruturado (ver questões em aberto). As demais chamadas ao GPT são tratadas na spec E.
- `descobrir_vagas_com_match` e `candidatar_na_vaga_externa` chamam `CalcularAtsScore`; recebem o avaliador por injeção opcional.

## Abordagem de Testes

### Testes Unidade

- `TestCalcularAtsScore`: um caso por falha dos gabaritos (Java/JavaScript, Git/digital, ORM/platforms, Golang/Go, grupos, versão, nível de ensino, nota 100 sem requisitos) e as notas dos oito casos como regressão.
- `TestCalculadorDeAnosDeExperiencia`: formatos de `periodo` em português e inglês, "Atual", períodos sobrepostos, cargo de suporte excluído.
- `TestCalculadorDeNota`: faixas, barreira, invariante metamórfico (propriedade com várias combinações).
- `TestSelecionadorDeTrechos` e `TestAnonimizadorDeTexto`: nenhum e-mail, telefone ou URL no trecho enviado.
- `TestAvaliadorDeEvidenciaJevClient`: cliente fake; faixas de Noul; falha do Jev.

### Testes de Serviço

`AnalisarAtsVaga` com fakes, e o endpoint com resposta antiga e nova.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Mover `menciona_tecnologia` e criar o catálogo (a regra de ciclo bloqueia o resto).
2. Casamento léxico, versão e grupos, em TDD com os gabaritos.
3. `CalculadorDeAnosDeExperiencia` e `CalculadorDeNota`.
4. Porta e adaptador de evidência, seletor de trechos e anonimizador.
5. Ajuste dos serviços, do schema e da injeção de dependências.

### Dependências Técnicas

Spec A concluída. A calibração das faixas depende da base da spec C.

## Monitoramento e Observabilidade

Logs `INFO`: nota, faixa, contagem por situação e número de consultas ao Jev. `WARNING` na degradação. Sem texto de currículo nos logs. A spec C mede latência e custo por análise.

## Considerações Técnicas

### Decisões Principais

- **Híbrido:** regras para o que tem nome, Jev só para descritivos e profundidade. Alternativas rejeitadas: só léxico (perde requisitos descritivos) e só semântico (falsos positivos e menos auditável).
- **Anos fora do Jev**, pela documentação (o modelo não calcula datas).
- **Trechos citados no resultado:** garante que não há cobertura inventada.

### Riscos Conhecidos

- `periodo` é texto livre, e currículos vindos de PDF só têm seções em texto. Fallback: extrair períodos por expressão regular do bloco de experiências; se falhar, anos ficam "não calculáveis" e entram como `INCERTO`.
- O Jev lê de forma literal: perguntas escritas com critérios explícitos e testadas com os casos.
- O catálogo cresce com o uso; começa com os termos dos oito casos.
- Uso de nota nula pode exigir ajuste no frontend (`AnaliseAtsResultado.tsx`).

### Conformidade com Padrões

`code-design-standards` (Domain Services puros, ports e adapters), contratos do `import-linter` (ciclo evitado com o `shared_kernel`), `back-end-general-rules` (contrato aditivo por pedido do autor), `testing-rules`, `general-rules`, `AGENTS.md`.

### Questões em Aberto

1. A extração do PDF envia nome e contato ao GPT. Aceitar como exceção, ou extrair esses campos localmente por padrões e enviar ao GPT só o restante?
2. Os valores de cobertura, as faixas e os limites de nota são iniciais; confirmar após a calibração da spec C.

### Arquivos relevantes e dependentes

`ats_score/domain/calcular_ats_score_service.py`, `ats_score/domain/resultado_ats_score.py`, `curriculo/domain/equivalencia_tecnologia.py`, `shared_kernel/domain/catalogo_localizacao.py` (modelo do catálogo), `curriculo/service_layer/analisar_ats_vaga/`, `vaga_externa/service_layer/descobrir_vagas_com_match/service.py`, `vaga_externa/service_layer/candidatar_na_vaga_externa/service.py`, `entrypoints/api/schemas/curriculo.py`, `entrypoints/api/dependencies.py`, `frontend/src/features/ajustar-vaga/AnaliseAtsResultado.tsx`.
