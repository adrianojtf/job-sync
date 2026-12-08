# Tech Spec JOB-0053 - Veracidade e qualidade do currículo adaptado

PRD: `prd-job-0053.md`. Origem: revisão crítica do currículo gerado para a vaga Kron Digital (achados A1 a A19).

## Resumo Executivo

A regra de veracidade passa do prompt para o domínio. Três peças novas sustentam a mudança: (1) um `NormalizadorDeCompetencias` determinístico, que também fecha o desvio de `com_skills_nas_competencias`; (2) uma `AuditoriaDoCurriculo`, serviço de domínio puro que produz `PendenciaDoCurriculo` com severidade; (3) um modelo de perfil com origem por skill, título, contato, tipo de experiência e nível de idioma em CEFR.

O LLM continua redigindo, com regras mais estritas: sem métrica inventada, voz e tempo definidos e skills só as do perfil. A alocação de conquistas entre cargos e o orçamento de tamanho são decididos em código, depois da redação. O gerador de PDF ganha cabeçalho com título e contato, períodos localizados e metadados. A tela de revisão reúne as pendências e pede reconhecimento das críticas antes do PDF.

Causas confirmadas no código (base das decisões): `RascunhoCurriculoAdaptado.com_skills_nas_competencias` e `PerfilEstruturado.com_tecnologias_das_experiencias` ignoram a whitelist do JOB-0044; `CasadorLexico._avaliar_idioma` só confere se o nome do idioma aparece; `reescrita_so_acrescenta_a_skill` valida só a forma; `ajustador_experiencia_openai_client.py` e `completador_blocos_experiencia_openai_client.py` autorizam "métricas plausíveis"; cada experiência é adaptada por uma chamada isolada; `SimpleDocTemplate` é criado sem metadados.

## Arquitetura do Sistema

### Visão Geral dos Componentes

Novos:

- `curriculo/domain/normalizador_de_competencias.py`: forma canônica, deduplicação por alias, descarte de item não técnico.
- `curriculo/domain/auditoria_do_curriculo.py` e `pendencia_do_curriculo.py`: regras de auditoria e VO `PendenciaDoCurriculo(codigo, severidade, secao, mensagem, acao)`.
- `curriculo/domain/alocador_de_conquistas.py`: atribui cada conquista a um único cargo.
- `curriculo/domain/orcamento_de_curriculo.py`: limites de itens por experiência, por antiguidade e relevância.
- `curriculo/domain/titulo_do_curriculo.py`: título derivado do cargo-alvo e da senioridade.
- `curriculo/domain/voz_verbal.py`: detecção determinística de voz e tempo pelo primeiro verbo da frase.
- `shared_kernel/domain/nivel_cefr.py`: enum A1 a C2 e comparação.
- `shared_kernel/domain/contato.py`: VO `ContatoDoCandidato` (telefone, cidade, UF, LinkedIn normalizado).
- `shared_kernel/domain/periodo.py` (existente): ganha formatação por idioma alvo.

Modificados:

- Perfil: `perfil_estruturado/domain/perfil_estruturado.py` (`Skill`, `titulo_profissional`, `contato`, `TipoExperiencia`, `produtos`, `Idioma.nivel_cefr`), `perfil_estruturado_repository_impl.py`, `montar_curriculo_do_perfil_estruturado_service.py`, extrator e completador de blocos.
- Currículo: `curriculo/domain/curriculo.py` e `rascunho_curriculo_adaptado.py` (título, contato, pendências, `com_skills_nas_competencias`), `selecao_de_competencias.py`, `competencias.py`.
- Vaga e ATS: `vaga/domain/analise_vaga.py` (`nivel_minimo` no requisito de idioma), `job_description_analyzer_client.py`, `serializador_analise.py`, `ats_score/domain/casamento_lexico.py` e `calculador_de_nota.py`.
- Redação: `ajustador_experiencia_openai_client.py`, `ajustador_texto_client.py`, `prompt_contexto_vaga.py`, `completador_blocos_experiencia_openai_client.py`, `adaptar_curriculo_para_vaga/service.py`.
- Adição de skill: `adicao_de_skill.py`, `perfil_estruturado.com_skill_na_experiencia`.
- Saída: `gerador_pdf_client.py`, `gerar_pdf_curriculo_revisado/service.py`, routers e schemas de `curriculo_adaptado` e `perfil_estruturado`.
- Frontend: `RevisaoCurriculoAdaptado.tsx`, `PontosParaConferir.tsx`, `LacunasTecnologiaAviso.tsx`, `SelecaoDeExperiencias.tsx`, `aplicar-adicao-de-skill.ts`, telas do perfil.

Fluxo: perfil, vaga e análise entram em `AdaptarCurriculoParaVaga`. O serviço aloca conquistas, redige por experiência (com o contexto das demais), normaliza competências, aplica o orçamento e roda a auditoria. O rascunho sai com pendências. A revisão do usuário refaz a auditoria a cada edição (cálculo local, sem IA). O PDF só é gerado com críticas reconhecidas.

## Design de Implementação

### Interfaces Principais

```python
class AuditoriaDoCurriculo:
    def auditar(self, rascunho: RascunhoCurriculoAdaptado, perfil: PerfilDeOrigem,
                analise: AnaliseVaga, hoje: date) -> tuple[PendenciaDoCurriculo, ...]: ...

class NormalizadorDeCompetencias:
    def normalizar(self, itens: Sequence[str]) -> tuple[str, ...]: ...  # canônico, sem duplicata, só técnicos

class AlocadorDeConquistas:
    def alocar(self, experiencias: Sequence[ExperienciaParaAvaliacao],
               afinidade: Callable[[str, int], float]) -> Mapping[int, tuple[str, ...]]: ...
```

`GerarPdfCurriculoRevisado` recebe `criticas_reconhecidas: bool` e levanta `PendenciasCriticasNaoReconhecidas` quando há crítica e o reconhecimento falta. Nenhuma porta de IA nova.

### Regras de auditoria (códigos)

| Código | Severidade | Regra |
|---|---|---|
| `OBRIGATORIO_SEM_EVIDENCIA` | crítica | requisito obrigatório ausente no perfil (usa o ATS e a seleção; grupo de alternativas considera a melhor situação, mas o aviso lista os membros ausentes) |
| `IDIOMA_ABAIXO_DO_NIVEL` | crítica | `nivel_cefr` do perfil menor que `nivel_minimo` da vaga |
| `IDIOMA_SEM_NIVEL_CEFR` | atenção | vaga exige nível e o perfil não tem CEFR |
| `VERSAO_NAO_CONFIRMADA` | atenção | requisito com versão e perfil sem versão citada |
| `METRICA_REPETIDA` | atenção | mesma métrica em mais de um cargo (usa `sao_parecidas` entre cargos) |
| `RESPONSABILIDADES_CLONADAS` | atenção | cargos da mesma empresa com sobreposição acima do limite |
| `SKILL_SEM_EVIDENCIA` | atenção | skill sem origem informada ou sem citação no texto da experiência |
| `VOZ_OU_TEMPO_MISTURADOS` | atenção | frases em voz ou tempo diferentes do alvo da experiência |
| `METRICA_FRACA` | atenção | conquista sem número ou resultado |
| `PROJETO_PESSOAL_EM_DESTAQUE` | atenção | experiência `PROJETO_PESSOAL` fora da relevância para a vaga |
| `PERIODOS_SOBREPOSTOS` | atenção | períodos que se sobrepõem entre empregos |

Limites (similaridade, número de bullets, tamanho) ficam em constantes nomeadas, a calibrar no padrão de `tests/avaliacao_analises`.

### Modelos de Dados

- `Skill(nome, origem: OrigemSkill)`; `OrigemSkill = INFORMADA | EXTRAIDA | ADICIONADA_ATS`. `ExperienciaProfissional.skills` passa a `tuple[Skill, ...]`, com a validação de duplicata pela forma canônica.
- `TipoExperiencia = EMPREGO | PROJETO_PESSOAL`; `produtos: tuple[str, ...]`.
- `PerfilEstruturado`: `titulo_profissional: str = ""`, `contato: ContatoDoCandidato`.
- `Idioma.nivel_cefr: NivelCefr | None`. O enum `NivelIdioma` permanece; o sistema não converte um no outro.
- `RequisitoTecnico.nivel_minimo: NivelCefr | None`, preenchido pelo analisador só quando o anúncio o declara (por exemplo, "Inglês B2").
- `RascunhoCurriculoAdaptado`: `titulo`, `contato`, `pendencias`.
- Persistência: migração `0008_perfil_qualidade_curriculo.sql` (colunas de título, contato, tipo e CEFR) e serialização das skills com origem. Dado legado vira `EXTRAIDA`, tipo `EMPREGO`, CEFR nulo. A serialização lê o formato antigo (lista de textos) e o novo.

### Endpoints de API

Sem rota nova de negócio. Mudanças de contrato:

- `POST` de adaptação devolve `pendencias`, `titulo` e `contato` no rascunho.
- `POST` de geração do PDF aceita `criticas_reconhecidas`; sem ele e com crítica, responde 409 com o código `PENDENCIAS_CRITICAS`.
- Rotas do perfil estruturado aceitam os campos novos. Os tipos do frontend são regenerados (`frontend/scripts/gerar-tipos.mjs`).
- `POST` de auditoria do rascunho (`/curriculo-adaptado/auditar`): recebe o rascunho editado e devolve as pendências, sem IA, para atualizar a tela a cada edição.

## Pontos de Integração

- OpenAI: prompts reescritos; nenhuma chamada nova. Anonimização existente cobre contato e produtos (`anonimizacao_do_contexto.py`).
- Jev (coerência, JOB-0052): sem mudança. Opcional: dimensão futura "tecnologia encaixada de forma coerente".
- Falha da IA: a auditoria e o normalizador são locais e continuam valendo.

## Abordagem de Testes

### Testes Unidade

TDD, um arquivo por componente em `src/jobsync/tests/curriculo/`, `perfil_estruturado/`, `ats_score/` e `vaga/`.

- `NormalizadorDeCompetencias`: "Postgres" e "PostgreSQL", "Apache Kafka" e "Kafka", "APIs REST" e "RESTful APIs" e "REST APIs", variações de React; caixa e acento; descarte de "Contas a Receber" e "Suporte técnico de primeiro nível"; termo da vaga sem evidência não entra.
- `com_skills_nas_competencias`: skill não técnica ou sem evidência não passa; ordem preservada.
- `CasadorLexico` e `CalculadorDeNota`: "Inglês — Intermediário" contra B2 vira `IDIOMA_ABAIXO_DO_NIVEL`; sem CEFR vira `IDIOMA_SEM_NIVEL_CEFR`; idioma citado sem nível exigido continua `APENAS_CITADO`.
- `AuditoriaDoCurriculo`: cada código da tabela, com caso positivo e negativo; mistura "Desenvolvi", "Desenvolveu" e "Desenvolve" em cargo encerrado.
- `AlocadorDeConquistas`: a mesma métrica em dois cargos fica em um só; empate decide pela afinidade e depois pela posição de origem.
- `OrcamentoDeCurriculo` e `TituloDoCurriculo`: cortes por antiguidade, título sem cargo não exercido.
- `reescrita_so_acrescenta_a_skill`: casos novos de encaixe incoerente.
- `ContatoDoCandidato` e `Periodo`: normalização de LinkedIn com acento, formatação de "Present" para "Atual" no idioma pt.
- Adapters com `ClienteOpenAI` falso: nenhum prompt contém "plausíveis" ou "propor métricas"; resposta com skill fora do perfil é descartada.
- PDF: metadados lidos com `pypdf` (título, autor, criador, produtor); cabeçalho com título e contato; ordem do texto no `pdftotext` (regressão de uma coluna).
- Serialização do perfil: leitura do formato legado.

### Testes de Serviço

- `AdaptarCurriculoParaVaga` com perfil de fixture parecido com o do caso Kron: afirma que as correções dos achados A1 a A13 e A17 e A18 aparecem como ausência do defeito ou como pendência (caso de ouro).
- `GerarPdfCurriculoRevisado`: 409 sem reconhecimento; 200 com reconhecimento.
- E2E (Playwright, `frontend/e2e/`): pendência crítica, reconhecimento e geração; adição rápida com confirmação por experiência.
- Regressão: `test_arquitetura.py`, `test_selecao_de_competencias.py`, `test_gerador_pdf_client.py`.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Contato, período localizado e metadados do PDF (sem IA, baixo risco; fecha A17, A18).
2. Normalizador de competências e correção de `com_skills_nas_competencias` (A6).
3. Modelo do perfil: `Skill` com origem, CEFR, tipo, título, contato, migração 0008 (base das demais).
4. Idioma e versão no analisador, no casador e no ATS (A5, A14).
5. Auditoria e pendências no rascunho, com endpoint de auditoria (A1, A2, A11, A12, A19).
6. Checkpoint do PDF e UI de pendências (A4, A5).
7. Prompts e redação: remoção das métricas inventadas, voz e tempo, alocação de conquistas, contexto entre cargos da mesma empresa (A1, A2, A3, A11).
8. Adição rápida mais segura (A3, A7, A13).
9. Enquadramento: título, orçamento e projeto pessoal (A8, A9, A10).
10. Perguntas de elucidação: produtos, framework por cargo, versão (A13, A15, A16).

### Dependências Técnicas

- A etapa 3 precede 4, 5 e 8. A etapa 5 precede 6 e 9.
- Nenhuma infraestrutura nova. ReportLab 5.0.1 já aceita `title`, `author`, `creator` e `producer`.

## Monitoramento e Observabilidade

- Logs sem texto do currículo (dado pessoal), no padrão de `_registrar_banco_de_conquistas`: contagem de pendências por código e severidade, itens descartados por evidência, itens fundidos por alias, conquistas realocadas.
- Medição de etapa com `medir_etapa` para a auditoria, a alocação e o orçamento (padrão do JOB-0051).
- Contador de "gerar mesmo assim" por código de pendência crítica.

## Considerações Técnicas

### Decisões Principais

- Regras de veracidade em domínio, não em prompt: o prompt falha em silêncio, o teste não.
- Checkpoint por reconhecimento, não bloqueio total: a decisão final é do usuário (decisão 1 da análise).
- Título derivado do cargo-alvo e editável, com confirmação (decisão 2).
- Nível CEFR informado pelo usuário. Alternativa rejeitada: mapear "Intermediário" para B1 ou B2 automaticamente, porque altera um dado do candidato.
- Ordem cronológica mantida. Alternativa rejeitada: reordenar projeto pessoal para o fim, porque quebra a convenção de ordem reversa.
- Alocação de conquistas em código depois da redação. Alternativa rejeitada: só instruir o LLM a não repetir, por não ter garantia.
- Auditoria local e síncrona, sem IA, para rodar a cada edição.

### Riscos Conhecidos

- Detecção de voz e tempo por léxico erra em verbos raros. Mitigação: severidade "atenção" e lista de verbos ampliável.
- Lista de itens técnicos incompleta descarta tecnologia válida. Mitigação: catálogo extensível, item descartado aparece em log e na revisão com opção de manter.
- Migração do formato de skills. Mitigação: leitura dos dois formatos e teste de legado.
- Limites de similaridade e de tamanho precisam de calibração com casos reais.
- Causa do Kubernetes ausente no caso de referência não confirmada (ver PRD, questão 6). A regra `OBRIGATORIO_SEM_EVIDENCIA` cobre o caso independentemente da causa.

### Conformidade com Padrões

Regras em `.windsurf/rules`: `back-end-general-rules.md`, `code-design-standards.md`, `general-rules.md` e `testing-rules.md`; e `AGENTS.md` (Hexagonal, DDD, TDD, KISS e YAGNI). Sem desvios previstos. Cuidado específico: regras novas ficam em `domain/` sem dependência de adapter, e os testes seguem o padrão `test_<componente>.py` existente.

### Arquivos relevantes e dependentes

Ver "Visão Geral dos Componentes". Referências lidas na análise: `curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`, `curriculo/domain/{plano_adaptacao,selecao_de_competencias,competencias,adicao_de_skill,rascunho_curriculo_adaptado}.py`, `ats_score/domain/{casamento_lexico,calculador_de_nota,calcular_ats_score_service}.py`, `perfil_estruturado/domain/{perfil_estruturado,blocos_experiencia,conquistas_parecidas}.py`, `curriculo/adapters/gerador_pdf_client.py`.
