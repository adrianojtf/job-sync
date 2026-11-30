# Especificação Técnica F: Pendências da geração do currículo (JOB-0048)

Complementa a Tech Spec E (`techspec-job-0048-e-geracao-curriculo.md`). Cobre o que a task 10.0 deixou fora.

## Resumo Executivo

Quatro itens: (1) anonimizar os pedidos ao GPT nos adaptadores de seção, experiência, equivalências e lacunas; (2) usar o catálogo de equivalências na `SelecaoDeCompetencias`; (3) separar `ajustes_de_redacao` e `lacunas` na resposta de sugestões de ATS; (4) refinar a métrica de falso positivo da base de medição para distinguir cobertura por grupo.

## Arquitetura do Sistema

| Componente | Situação |
|---|---|
| `ContextoVaga` (`curriculo/domain`) | Modificado: campo `termos_pessoais: tuple[str, ...] = ()` |
| `AdaptarCurriculoParaVaga`, `CandidatarNaVagaExterna`, `curriculo_router`, `schemas/curriculo.py` | Ajustados: preenchem `termos_pessoais` (nome completo, e-mail, links) |
| `ajustador_texto_client`, `ajustador_experiencia_openai_client`, `identificador_equivalencias_openai_client`, `identificador_lacunas_openai_client` | Modificados: anonimizam o texto do candidato antes do envio |
| `selecao_de_competencias.py` | Modificado: casamento pelo catálogo de equivalências |
| `gerar_sugestoes_ats_client.py`, `GerarSugestoesAtsPort`, `AnalisarAtsResponse` | Modificados: resposta com `ajustes_de_redacao` e `lacunas` |
| `tests/avaliacao_analises/metricas.py` | Modificado: falso positivo exclui cobertura por grupo |

## Design de Implementação

### Anonimização

`ContextoVaga` já viaja a todos os adaptadores. Os `termos_pessoais` entram nele para não mudar as portas. Cada adaptador monta `AnonimizadorDeTexto.para_nome(...)` e aplica ao conteúdo do candidato. O texto devolvido pelo GPT não é desanonimizado: nenhum marcador `[removido]` pode entrar no currículo. Teste: o prompt não contém os termos, e a saída do adaptador não contém `[removido]`. Ponto de atenção: o prompt do perfil pode usar o nome hoje (questão em aberto da spec E); validar o texto gerado.

### Catálogo na seleção

`SelecaoDeCompetencias` usa `menciona_tecnologia` do `curriculo/domain/equivalencia_tecnologia`. Trocar por `menciona_termo` e `catalogo_equivalencias` do `shared_kernel` (spec B), mantendo a assinatura. `curriculo` já depende de `shared_kernel`, então o `import-linter` não muda. Os testes atuais seguem como rede de segurança.

### Sugestões de ATS

A resposta passa de `tuple[str, ...]` para um objeto com `ajustes_de_redacao` e `lacunas`. O prompt pede as duas listas em JSON. O campo antigo `sugestoes` continua na API (concatenação das duas), e os novos entram de forma aditiva. O parser tolera a resposta antiga do modelo (lista única vira `ajustes_de_redacao`).

### Métrica de falso positivo

`CalculadorDeErrosDeCasamento` recebe, por requisito, se pertence a um grupo. Requisito de grupo coberto por um equivalente fica fora dos falsos positivos e passa a aparecer numa lista própria `cobertos_por_grupo` no relatório.

## Abordagem de Testes

- `TestAnonimizacao...` por adaptador: prompt sem nome, e-mail e links; saída sem `[removido]`.
- `TestSelecaoDeCompetencias`: equivalência do catálogo (por exemplo, "Postgres" cobre "PostgreSQL").
- `TestGerarSugestoesAtsClient`: resposta nova e antiga; schema e rota com campos aditivos; teste de frontend se o resultado for exibido.
- `TestCalculadorDeErrosDeCasamento`: grupo coberto não conta como falso positivo.
- Regressão: `tests/curriculo`, `tests/vaga_externa`, `tests/entrypoints`.

## Sequenciamento

1. Métrica (isolada, sem impacto no produto).
2. Catálogo na seleção.
3. Anonimização (toca mais arquivos).
4. Sugestões separadas (contrato aditivo e frontend).

## Considerações Técnicas

### Riscos

- Anonimizar o perfil muda o texto gerado se o prompt usa o nome; revisar com o autor.
- O catálogo pode ampliar demais as permissões de Competências; manter a regra de nunca afirmar o que o candidato não tem.

### Conformidade

`code-design-standards`, `testing-rules` (`TestX`, só `unittest.mock`), `back-end-general-rules` (contratos aditivos), `import-linter`, `AGENTS.md`.

### Questões em aberto

1. Aceitar o campo `termos_pessoais` em `ContextoVaga`, ou preferir um parâmetro no construtor de cada adaptador?
