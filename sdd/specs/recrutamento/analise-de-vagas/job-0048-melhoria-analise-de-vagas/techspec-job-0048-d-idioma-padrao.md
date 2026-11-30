# Especificação Técnica D: Idioma padrão do currículo (JOB-0048)

PRD: `prd-job-0048.md` (requisito 21 e história 5). Depende da spec A (`ClienteJev` com Choice).

## Resumo Executivo

Hoje o seletor "Idioma do currículo" abre sempre em português, e o backend não detecta idioma. A solução detecta o idioma da descrição da vaga com o **Jev** (uma pergunta Choice com três opções: português, inglês, outro), mais barato que o GPT, e define o padrão do seletor. O usuário continua podendo trocar. Se o Jev estiver indisponível, a confiança for baixa ou o idioma for "outro", o padrão volta a ser português.

O custo é desprezível: uma vaga de cerca de mil tokens custa cerca de US$ 0,00004 no preço de entrada do Jev (US$ 0,042 por milhão de tokens; a saída é gratuita), valor calculado a partir do preço da documentação.

## Arquitetura do Sistema

### Visão Geral dos Componentes

| Componente | Camada | Situação |
|---|---|---|
| `DetectorDeIdiomaPort` | `vaga/domain` | Novo |
| `DetectorDeIdiomaJevClient` | `vaga/adapters` | Novo |
| `DetectarIdiomaDaVaga` (+ DTOs e validator) | `vaga/service_layer` | Novo |
| Rota `POST /v1/vagas/deteccoes-de-idioma` e schemas | `entrypoints/api` | Nova |
| Hook de detecção com atraso (`use-idioma-da-vaga.ts`) | `frontend/src/features/ajustar-vaga` | Novo |
| `AjustarVagaPage.tsx`, `DescobrirVagasPage.tsx` | frontend | Modificados |

Fluxo: o usuário cola ou lê a descrição, o hook aguarda a pausa na digitação, chama a rota, e o seletor recebe o idioma, a menos que o usuário já o tenha escolhido.

## Design de Implementação

### Interfaces Principais

```python
class DetectorDeIdiomaPort(ABC):
    @abstractmethod
    def detectar(self, descricao_vaga: str) -> IdiomaDetectado: ...

@dataclass(frozen=True)
class IdiomaDetectado:
    idioma: str          # "pt" ou "en", dentro de IDIOMAS_SUPORTADOS
    confianca: float
    detectado: bool      # falso quando caiu no padrão
```

O adaptador usa `ClienteJev.avaliar_escolhas` com uma pergunta de três opções e critérios curtos, e uma amostra do texto (primeiros 1.500 caracteres, que bastam e limitam o custo). Limiar de confiança inicial: 0,6, a calibrar com os oito casos. A lista de idiomas aceitos reaproveita `IDIOMAS_SUPORTADOS` de `shared_kernel/domain/rotulos_blocos_experiencia.py`.

### Modelos de Dados

Sem persistência nova. O idioma escolhido continua indo em `idioma_alvo` nos pedidos de adaptação, como hoje.

### Endpoints de API

`POST /v1/vagas/deteccoes-de-idioma`, no mesmo padrão de `/vagas/avaliacoes` e `/vagas/extracoes`.

- Entrada: `{"descricao_vaga": "..."}`.
- Resposta 200: `{"idioma": "en", "confianca": 0.93, "detectado": true}`.
- 422 para descrição vazia. Sem chave do Jev, devolve 200 com `idioma: "pt"` e `detectado: false`, porque a ausência do Jev não deve atrapalhar o fluxo.

### Frontend

- **Ajustar para uma vaga:** o formulário tem `idioma: "pt"` no valor inicial e já observa `descricaoDigitada`. O hook dispara a detecção 800 ms depois da última alteração, com no mínimo 200 caracteres, e grava com `form.setValue("idioma", ...)` apenas se o campo ainda não estiver sujo (`dirtyFields.idioma`). Troca manual nunca é sobrescrita. Resultado em cache por hash do texto, para não repetir a chamada.
- **Descobrir vagas:** o seletor fica no formulário de busca, antes de existir uma vaga. O padrão por vaga é aplicado quando o usuário abre uma vaga encontrada para candidatura, usando a descrição dela. O idioma do formulário de busca passa a valer só como valor inicial.
- O idioma detectado aparece como dica discreta ao lado do seletor ("detectado: inglês") e some se o usuário trocar.

## Pontos de Integração

Jev (`ClienteJev`). Sem chave ou com falha, o caso de uso devolve o padrão português e registra `WARNING`. O texto enviado é só o início da descrição da vaga, sem dados do currículo.

## Abordagem de Testes

### Testes Unidade

- `TestDetectorDeIdiomaJevClient`: cliente fake para português, inglês, "outro" e confiança baixa; falha do cliente.
- `TestDetectarIdiomaDaVaga`: descrição vazia levanta erro de validação; Jev indisponível devolve o padrão.
- Roteador: 200, 422 e o caso sem chave.
- Frontend (testes `.test.ts(x)` já usados na pasta): o hook respeita o atraso e o mínimo de caracteres; não sobrescreve escolha manual; usa o cache.

### Testes de Serviço

As oito vagas da base têm idioma conhecido (001, 004, 007 e 008 em inglês; 002, 003, 005 e 006 em português) e validam a detecção na suíte da spec C, com chave real.

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. `IdiomaDetectado`, porta e caso de uso (TDD).
2. Adaptador do Jev e rota.
3. Hook e ajuste de `AjustarVagaPage.tsx`.
4. Ajuste de `DescobrirVagasPage.tsx` (depende de conferir como o idioma chega à candidatura).

### Dependências Técnicas

Spec A com `avaliar_escolhas`. Independente das specs B, C e E, e pode sair primeiro.

## Monitoramento e Observabilidade

`INFO` com idioma, confiança e se foi o padrão; `WARNING` quando o Jev falha. Métrica simples: taxa de detecções que caíram no padrão e taxa de trocas manuais logo após a detecção (indício de erro).

## Considerações Técnicas

### Decisões Principais

- **Jev em vez de biblioteca local ou GPT**, por decisão do autor: custo e latência baixos, e a infraestrutura já existe. Alternativa rejeitada: biblioteca local, que não custa nada nem sai da máquina, mas adiciona uma dependência; ela serve de plano B se a taxa de queda para o padrão for alta.
- **Detecção no backend**, para o cliente web e a extensão do Chrome usarem a mesma regra.
- **Padrão seguro:** em qualquer dúvida, português, como hoje.

### Riscos Conhecidos

- Vagas bilíngues ou com trechos longos de outro idioma: a amostra inicial pode enganar; mitigado pelo limiar e pela troca manual.
- Dependência do Jev para um recurso de conveniência: a falha é silenciosa por desenho.
- O formato de resposta do SDK deve ser confirmado (spec A).

### Conformidade com Padrões

`code-design-standards`, `back-end-general-rules` (rota no plural, nome no padrão existente), `testing-rules`, `general-rules`, contratos do `import-linter`, `AGENTS.md`.

### Questões em Aberto

1. Confirmar como o idioma chega à candidatura na tela "Descobrir vagas" antes de alterar o hook de lá.
2. A extensão do Chrome (`extensao-chrome`) também escolhe idioma? Não verifiquei.

### Arquivos relevantes e dependentes

`shared_kernel/domain/rotulos_blocos_experiencia.py`, `shared_kernel/adapters/cliente_jev_client.py`, `entrypoints/api/routers/vaga_router.py`, `entrypoints/api/schemas/vaga.py`, `entrypoints/api/dependencies.py`, `frontend/src/features/ajustar-vaga/AjustarVagaPage.tsx`, `frontend/src/features/descobrir-vagas/DescobrirVagasPage.tsx`, `frontend/src/features/ajustar-vaga/use-ajustar-vaga.ts`, `frontend/src/api/schema.d.ts`.
