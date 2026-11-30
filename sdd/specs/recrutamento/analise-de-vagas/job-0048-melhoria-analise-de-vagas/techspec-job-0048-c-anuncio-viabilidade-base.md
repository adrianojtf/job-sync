# Especificação Técnica C: Análise do anúncio, estudo do Jev e base de referência (JOB-0048)

PRD: `prd-job-0048.md` (requisitos 24 a 26, 27 a 30 e 32 a 34). Depende da spec A (`ClienteJev` com Choice e Noul). Alimenta a calibração da spec B.

## Resumo Executivo

Três entregas ligadas. (1) A avaliação do anúncio (Jev, JOB-0013) passa a informar se senioridade, modalidade e tipo de contrato estão informados e a pontuar sinais de alerta, com score geral ponderado. (2) Uma **suíte de medição** roda as análises sobre a base de vagas de referência e compara com os gabaritos anotados à mão. (3) Essa mesma suíte conduz o **estudo de viabilidade do Jev**: concordância, consistência entre execuções, latência e custo.

O texto das vagas não entra no Git, por serem de terceiros. As vagas ficam no próprio sistema, com a descrição, e o usuário as exclui manualmente. O repositório guarda só os gabaritos (JSON) e o índice das vagas (local, ignorado pelo Git).

## Arquitetura do Sistema

### Visão Geral dos Componentes

| Componente | Camada | Situação |
|---|---|---|
| `AvaliacaoDescricaoVaga`, `InformacoesDoAnuncio`, `SinaisDeAlerta` | `vaga/domain/avaliacao_descricao_vaga.py` | Modificado |
| `calcular_score_ponderado` | `shared_kernel/domain/score_avaliacao.py` | Novo (ao lado de `calcular_score_geral`) |
| `AvaliadorDescricaoVagaJevClient` | `vaga/adapters` | Modificado |
| `AvaliacaoDescricaoVagaResponse` | `entrypoints/api/schemas/vaga.py` | Modificado |
| Suíte `tests/avaliacao_analises/` (carregador, métricas, relatório) | `tests` | Nova |
| Gabaritos `caso-00N.json` | `tests/avaliacao_analises/gabaritos/` | Novos |

## Design de Implementação

### Análise do anúncio

`AvaliadorDescricaoVagaJevClient` mantém as quatro perguntas Score (completude, clareza, relevância, inclusão) e acrescenta, na mesma requisição:

- três perguntas **Noul**: "o anúncio informa a senioridade", "a modalidade de trabalho" e "o tipo de contrato", cada uma com critérios verdadeiro e falso;
- duas perguntas **Score** de cinco níveis: `exigencia_desproporcional` e `descricao_generica`.

Salário e benefícios ficam de fora, por decisão do autor. O Jev avalia todas as perguntas em paralelo contra o mesmo estado, então a latência quase não muda.

`AvaliacaoDescricaoVaga` ganha `informacoes` (os três itens, com o valor Noul) e `sinais_de_alerta`. O score geral passa a usar `calcular_score_ponderado`, com pesos iniciais em constantes do domínio e a calibrar: completude 0,30, clareza 0,25, relevância 0,25, inclusão 0,10, sinais de alerta (invertido) 0,10. A avaliação continua não bloqueante. Contrato aditivo, com campos novos opcionais.

### Formato do gabarito

```json
{"caso": "004", "idioma": "en", "senioridade": null,
 "requisitos": [{"nome": "Java", "importancia": "OBRIGATORIO",
   "profundidade": "SOLIDO", "anos_minimos": 5, "grupo": null,
   "situacao_no_curriculo_base": "COBERTO_COM_EVIDENCIA"}],
 "nota_atual": 22}
```

Cada caso (001 a 008) vira um arquivo com a decisão final do autor, a nota atual medida e o status da anotação (independente, parcial ou delegada), para separar os casos que entram no cálculo de concordância.

### Suíte de medição

`tests/avaliacao_analises/`, executada só quando `JOBSYNC_AVALIACAO=1` (os testes se pulam sem essa variável, sem alterar o `pytest.ini`). A suíte lê:

- `mapa-local.json` (ignorado pelo Git): para cada caso, o `id` da vaga no sistema do autor e o caminho do currículo-base;
- o texto da vaga, da tabela `vaga`, e o currículo, do caminho local.

Métricas por caso e agregadas:

| Métrica | Como mede |
|---|---|
| Concordância de importância | Itens iguais ao gabarito sobre o total, só nos casos independentes |
| Erros de casamento | Falsos positivos e negativos contra `situacao_no_curriculo_base` |
| Nota | Nota nova contra a nota atual e a faixa esperada |
| Consistência | Mesma entrada em 5 execuções: variação da importância, das situações e da nota |
| Latência e custo | Tempo por análise e tokens enviados, com custo pelo preço do Jev (US$ 0,042 por milhão de tokens de entrada) |

Saída: `resultados-medicao-<data>.md` na pasta da spec, com tabelas e a lista das divergências. A meta do PRD é 85% de concordância de importância nos casos independentes. A concordância medida à mão no caso 004 foi de 62,5%.

### Estudo do Jev

O Jev é o padrão para classificar importância (spec A) e evidência (spec B). A suíte mede se isso se sustenta: se a concordância ou a consistência ficar abaixo da meta, ou o custo ou a latência passarem do aceitável, implementa-se um adaptador GPT atrás da mesma porta e a suíte compara os dois. Sem reprovação, não há adaptador GPT (YAGNI). O resultado do estudo vai em `resultados-estudo-jev.md`, por caso de uso: importância, evidência, idioma (spec D) e sinais de alerta.

## Pontos de Integração

- **Jev** e **banco de dados** (tabela `vaga`) só na suíte e na avaliação do anúncio.
- A suíte nunca imprime nem grava o texto das vagas nem do currículo.

## Abordagem de Testes

### Testes Unidade

- `TestCalcularScorePonderado`: pesos, soma 1, dimensões ausentes.
- `TestAvaliadorDescricaoVagaJevClient`: as cinco perguntas novas com cliente fake; mapeamento de Noul para "informado".
- `TestAvaliacaoDescricaoVaga` e o schema da resposta: campos novos opcionais.
- Métricas da suíte: `TestCalculadorDeConcordancia` e `TestCalculadorDeConsistencia` com gabaritos sintéticos pequenos, escritos pela equipe e sem texto de terceiros.

### Testes de Serviço

A própria suíte de medição (com `JOBSYNC_AVALIACAO=1`) é o teste de serviço, contra o Jev real.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Gabaritos dos casos 001 a 008 a partir dos arquivos `caso-referencia-*`.
2. Carregador e métricas (com gabaritos sintéticos nos testes).
3. Medição da linha de base (notas atuais) antes de qualquer mudança das specs A e B.
4. Análise do anúncio ampliada.
5. Medição após as specs A e B, relatório e estudo do Jev.

### Dependências Técnicas

- As oito vagas precisam existir no sistema do autor, com a descrição (por captura pela API ou pela tela). O texto não está no repositório.
- Chave do Jev (`TYPESAFE_API_KEY`) e do GPT para a medição completa.

## Monitoramento e Observabilidade

A suíte registra por execução: casos rodados, tempo total e custo estimado. As exclusões de vaga e o estado do Jev seguem os logs das specs A e B.

## Considerações Técnicas

### Decisões Principais

- **Gabarito versionado, texto não versionado:** respeita o direito sobre os textos e serve a qualquer máquina com as vagas carregadas.
- **Medição fora do `pytest` padrão:** testes dependentes de rede, custo e chave não entram na execução comum.
- **Casos independentes separados dos delegados:** a meta de 85% só vale para os independentes (002, 004, 006 e 007; os casos 005 e 008 são parciais, e o 001 e o 003 foram aceitos ou delegados).

### Riscos Conhecidos

- Base pequena (8 de 10 vagas), anotada por uma pessoa: concordância mede o critério do autor, não o do mercado.
- O custo e a latência do Jev dependem de limites que podem mudar; medidos a cada rodada, não assumidos.
- Os pesos do score do anúncio são iniciais.

### Conformidade com Padrões

`code-design-standards`, `back-end-general-rules` (contrato aditivo), `testing-rules` (a suíte segue a nomenclatura `TestX`, sem comentários), `general-rules`, `AGENTS.md`.

### Questões em Aberto

1. Como carregar as oito vagas no sistema: capturá-las pela tela, pela API ou por um script único. O texto precisa vir do autor.
2. A lista final de sinais de alerta será definida ao anotar a base; hoje só há "exigência desproporcional" e "descrição genérica".

### Arquivos relevantes e dependentes

`vaga/domain/avaliacao_descricao_vaga.py`, `vaga/adapters/avaliador_descricao_vaga_jev_client.py`, `shared_kernel/domain/score_avaliacao.py`, `entrypoints/api/schemas/vaga.py`, `tests/vaga/test_avaliador_descricao_vaga_jev_client.py`, `pytest.ini`, `sdd/specs/.../caso-referencia-*.md`, `.gitignore`.
