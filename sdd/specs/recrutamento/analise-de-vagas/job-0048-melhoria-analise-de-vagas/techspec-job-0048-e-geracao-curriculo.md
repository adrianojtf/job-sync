# Especificação Técnica E: Geração do currículo adaptado com a análise nova (JOB-0048)

PRD: `prd-job-0048.md` (requisito 31, e a regra de nunca afirmar além do comprovado). Fase 2: só começa depois das specs A, B e C, com a análise validada pela base.

## Resumo Executivo

A geração (`AdaptarCurriculoParaVaga`) já usa a mesma análise de vaga (porta `JobDescriptionAnalyzerPort`), mas só lê a lista de requisitos por tipo (explícito e implícito) e a ambiguidade. Como os requisitos agora têm importância, profundidade, versão e grupos, cada ponto que monta prompts ou seleciona conteúdo precisa ser ajustado, senão a melhoria não chega ao currículo.

A proposta reúne a formatação dos requisitos para prompts em **um único módulo** (hoje cada adaptador monta a sua lista), prioriza o que destacar pela importância, trata grupos "ou" como um item, respeita a profundidade comprovada e **só inclui uma versão da tecnologia se o candidato confirmar** que a usou. A separação entre ajuste de redação e lacuna real passa a orientar as sugestões. Todas as chamadas ao GPT recebem currículo anonimizado.

## Arquitetura do Sistema

### Visão Geral dos Componentes

| Componente | Situação |
|---|---|
| `requisitos_para_prompt.py` (formatador único) em `curriculo/adapters` | Novo |
| `ajustador_texto_client.py` (prompt de cada seção) | Modificado |
| `ajustador_experiencia_openai_client.py` (lista de requisitos) | Modificado |
| `SelecaoDeCompetencias.selecionar` (`curriculo/domain`) | Modificado |
| `identificador_equivalencias_openai_client.py` | Modificado |
| `identificador_lacunas_openai_client.py` (pergunta de versão a confirmar) | Modificado |
| `gerar_sugestoes_ats_client.py` | Modificado |
| `AdaptarCurriculoParaVaga` (`service_layer`) | Ajustado |
| Anonimização dos pedidos ao GPT (usa `AnonimizadorDeTexto` da spec B) | Aplicado nos adaptadores acima |

A geração não calcula o ATS hoje. O ATS roda na análise isolada e nos fluxos de vaga externa. Isso não muda: as sugestões de ATS passam a consumir as avaliações novas (spec B).

## Design de Implementação

### Interfaces Principais

```python
def descrever_requisitos(analise: AnaliseVaga) -> str:
    """Texto para prompts: blocos Obrigatórios, Esperados, Desejáveis e Contexto;
    grupos como 'qualquer um de: ...'; profundidade e versão ao lado do nome."""
```

`SelecaoDeCompetencias.selecionar` mantém a assinatura (`itens_do_candidato`, `textos_das_experiencias`, `requisitos_da_vaga`, `equivalencias`) e o resultado, e passa a: (1) ordenar os itens permitidos por importância do requisito que cobrem; (2) tratar um grupo como coberto por qualquer membro; (3) usar o catálogo de equivalências da spec B no lugar de comparação textual simples.

### Regras de geração (nos prompts e na seleção)

1. **Prioridade:** destacar primeiro o que cobre requisitos obrigatórios, depois esperados e desejáveis. Contexto não vira conteúdo.
2. **Profundidade:** não escrever "sólida experiência" para requisito pedido como sólido sem evidência de uso; "noções" aceita tecnologia apenas citada.
3. **Grupos:** citar o membro que o candidato realmente usou, sem listar todas as alternativas.
4. **Versão:** só entra no texto se confirmada pelo candidato. O `identificador_lacunas` gera a pergunta ("você usou Java 11 ou superior?") pelo fluxo de elucidação existente (JOB-0043); sem confirmação, a tecnologia aparece sem versão.
5. **Lacuna real:** requisito ausente sem evidência adjacente nunca é afirmado. O adaptador de sugestões o marca como lacuna, e não como ajuste de redação.
6. **Idioma:** o `idioma_alvo` já existente decide o idioma do texto; o padrão vem da spec D.

### Modelos de Dados

Sem tabelas novas. `ContextoVaga` já carrega `analise_vaga` e passa a carregar os campos novos pelo próprio `AnaliseVaga`. A resposta de sugestões de ATS ganha, de forma aditiva, a separação `ajustes_de_redacao` e `lacunas`.

### Endpoints de API

Sem rotas novas. `AdaptarCurriculoParaVagaOutputDto` continua expondo `analise_vaga`; o schema aditivo da spec A cobre os campos novos. A confirmação de versão reutiliza as rotas de perguntas sobre a vaga (JOB-0043).

## Pontos de Integração

OpenAI (já usado). Cada chamada passa por `AnonimizadorDeTexto` antes do envio: o currículo vai sem e-mail, telefone, links e nome do perfil. O prompt da seção de perfil usa o nome por referência ("o candidato"), nunca o nome real. A extração do PDF continua como exceção descrita na spec B.

## Abordagem de Testes

### Testes Unidade

- `TestRequisitosParaPrompt`: blocos, grupos, profundidade e versão; análise antiga sem campos novos produz o texto equivalente ao atual.
- `TestSelecaoDeCompetencias`: ordem por importância, grupo coberto por um membro, equivalência do catálogo; os testes atuais continuam passando.
- Adaptadores (`TestAjustadorTextoClient`, `TestAjustadorExperienciaOpenAIClient`, `TestIdentificadorEquivalenciasOpenAIClient`, `TestIdentificadorLacunasOpenAIClient`, `TestGerarSugestoesAtsClient`): o prompt enviado contém os blocos novos e não contém dados pessoais; mocks de `ClienteOpenAI` apenas.
- `TestAdaptarCurriculoParaVaga`: versão só entra no resultado quando confirmada.

### Testes de Serviço

Regressão nos testes existentes da geração (`tests/curriculo`). Avaliação de qualidade fora do `pytest`: o autor revisa, nos casos 001 a 008, o currículo gerado antes e depois da mudança. A base da spec C mede a análise, não o currículo; esta revisão é a única medida de ganho na geração.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Formatador único e testes de equivalência com o texto atual (refatoração sem mudar o comportamento).
2. Anonimização nos adaptadores que enviam currículo.
3. `SelecaoDeCompetencias` com importância, grupos e catálogo.
4. Prompts de seção e de experiência com as regras de profundidade e grupo.
5. Versão a confirmar (lacunas e fluxo de perguntas) e separação de sugestões.
6. Revisão comparativa pelo autor com os oito casos.

### Dependências Técnicas

Specs A e B concluídas; spec C com a análise medida e as faixas calibradas. Chaves da OpenAI e do Jev.

## Monitoramento e Observabilidade

`INFO` com a quantidade de requisitos por importância enviados ao prompt e a contagem de versões confirmadas ou omitidas. Medir o tamanho dos prompts (tokens), já que a análise mais detalhada aumenta o texto. Sem dados pessoais nem texto de currículo nos logs.

## Considerações Técnicas

### Decisões Principais

- **Um formatador, cinco consumidores (DRY):** evita que cada adaptador interprete a análise de um jeito.
- **Versão só com confirmação:** o autor pediu incluir a versão da vaga no currículo; para não afirmar experiência que o candidato não tem, a inclusão depende de confirmação, pelo fluxo de perguntas já existente.
- **Entrega em duas fases:** a geração só consome a análise depois de validada. Se a análise nova estiver errada, o currículo pioraria sem que a base percebesse.

### Riscos Conhecidos

- Prompts maiores aumentam custo e latência; o formatador resume contexto e limita a lista.
- Hipótese não medida: a análise detalhada melhora o currículo. A revisão do autor é o teste; se não melhorar, a fase 2 pode ser revertida sem afetar A, B e C.
- Mudanças em `SelecaoDeCompetencias` afetam quem a usa; manter os testes atuais como rede de segurança.

### Conformidade com Padrões

`code-design-standards`, `testing-rules` (nomenclatura `TestX`, mocks só de `unittest.mock`), `general-rules` (refatoração contínua e TDD), `back-end-general-rules` (contratos aditivos), contratos do `import-linter`, `AGENTS.md` (mudanças só nas partes relacionadas).

### Questões em Aberto

1. O prompt do perfil usa o nome do candidato hoje? Se sim, o formato "o candidato" altera o texto gerado e deve ser validado.
2. O limite de tamanho dos prompts com a análise detalhada precisa de medição real.

### Arquivos relevantes e dependentes

`curriculo/service_layer/adaptar_curriculo_para_vaga/service.py` e `dtos.py`, `curriculo/domain/contexto_vaga.py`, `curriculo/domain/selecao_de_competencias.py`, `curriculo/adapters/ajustador_texto_client.py`, `curriculo/adapters/ajustador_experiencia_openai_client.py`, `curriculo/adapters/identificador_equivalencias_openai_client.py`, `curriculo/adapters/identificador_lacunas_openai_client.py`, `curriculo/adapters/gerar_sugestoes_ats_client.py`, `entrypoints/api/schemas/curriculo.py`.
