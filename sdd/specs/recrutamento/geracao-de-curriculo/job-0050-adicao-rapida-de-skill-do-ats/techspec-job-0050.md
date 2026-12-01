# Especificação Técnica (JOB-0050): Adição rápida de skill do ATS

PRD: [prd-job-0050.md](prd-job-0050.md). Status: Rascunho.

## Resumo Executivo

O painel do ATS (JOB-0049) ganha um botão "+" nos pontos de destino skill. O "+" abre um modal em que o candidato marca as experiências, e uma **única chamada de IA** devolve, por experiência marcada, a proposta de reescrever uma responsabilidade existente para incluir a tecnologia. O candidato vê o antes e o depois e aceita ou recusa cada proposta.

A veracidade é garantida em código: a proposta só é aceita se preservar o texto original, acrescentar a skill e poucas palavras, e não trouxer número novo. A mesma regra roda de novo ao gravar no perfil. Um novo endpoint grava a skill e as reescritas aceitas na experiência do perfil, em uma única operação, respeitando `gravar_elucidacoes_no_perfil`. No front, a aplicação ao formulário reaproveita `aplicarItens`, e a reavaliação do ATS é a da JOB-0049.

## Arquitetura do Sistema

### Visão Geral dos Componentes

**Back-end (`src/jobsync`), novos:**

- `curriculo/domain/adicao_de_skill.py`: `ExperienciaParaEncaixe`, `PropostaDeEncaixe` e `reescrita_so_acrescenta_a_skill` (a guarda).
- `curriculo/domain/encaixador_de_skill_port.py`: porta de IA.
- `curriculo/service_layer/propor_encaixe_de_skill/` (`service.py`, `dtos.py`, `validator.py`).
- `curriculo/adapters/encaixador_de_skill_openai_client.py`.
- `perfil_estruturado/service_layer/aplicar_adicao_de_skill_no_perfil/` (`service.py`, `dtos.py`, `validator.py`).

**Back-end, modificados:**

- `curriculo/domain/elucidacao.py`: `_numeros` vira `numeros_do_texto`, público, para a guarda reaproveitar.
- `perfil_estruturado/domain/perfil_estruturado.py`: `ExperienciaProfissional.tem_responsabilidade` e `PerfilEstruturado.com_responsabilidade_substituida`.
- `entrypoints/api/schemas/` (`encaixe_de_skill.py` novo, `perfil_estruturado.py`), `routers/curriculo_router.py`, `routers/perfil_estruturado_router.py`, `dependencies.py`.
- `tests/e2e/app_e2e.py`: dublê de IA da nova porta.

**Front-end (`frontend/src`), novos:**

- `features/ajustar-vaga/AdicionarSkillModal.tsx`: seleção das experiências, confirmação e prévia.
- `features/ajustar-vaga/AdicionarResponsabilidadeModal.tsx`: adição de responsabilidade, sem IA (ver decisão 6).
- `features/ajustar-vaga/SelecaoDeExperiencias.tsx`: caixas de marcação e confirmação de veracidade, compartilhadas pelos dois modais.
- `features/ajustar-vaga/aplicar-adicao-de-skill.ts`: regra pura de aplicação ao formulário.
- `features/ajustar-vaga/indice-no-perfil.ts`: localiza a experiência no perfil por cargo e empresa, hoje embutido em `ElucidarEMelhorar.tsx`.

**Front-end, modificados:** `PainelAts.tsx` (botão "+"), `RevisaoCurriculoAdaptado.tsx`, `ElucidarEMelhorar.tsx` (passa a usar `indice-no-perfil.ts`), `api/api-client.ts`, `api/http-api-client.ts`, `api/tipos.ts` e `api/schema.d.ts`.

**Fluxo de dados:** o "+" abre o modal. Ao continuar, o front envia a skill e as experiências marcadas (com as responsabilidades atuais do formulário) ao endpoint de propostas. O modal mostra as propostas. Ao aplicar, `aplicarAdicaoDeSkill` atualiza o formulário, o front chama a gravação no perfil quando ligada, e o painel avisa que a nota está desatualizada até o candidato clicar em "Reavaliar".

## Design de Implementação

### Interfaces Principais

```python
class EncaixadorDeSkillPort(ABC):
    @abstractmethod
    def propor(self, skill: str, experiencias: tuple[ExperienciaParaEncaixe, ...],
               contexto: ContextoVaga) -> tuple[PropostaDeEncaixe, ...]: ...

def reescrita_so_acrescenta_a_skill(original: str, reescrita: str, skill: str) -> bool: ...
```

`PerfilEstruturado.com_responsabilidade_substituida(indice, original, nova)` devolve o perfil novo e levanta `ValueError` se o original não existir na experiência, no padrão dos métodos `com_*` da JOB-0049.

### Modelos de Dados

```python
@dataclass(frozen=True)
class ExperienciaParaEncaixe:
    indice: int                       # posição no currículo em edição
    cargo: str
    empresa: str
    responsabilidades: tuple[str, ...]

@dataclass(frozen=True)
class PropostaDeEncaixe:
    indice_experiencia: int
    indice_responsabilidade: int
    original: str
    reescrita: str
```

**Guarda (`reescrita_so_acrescenta_a_skill`), em código e sem IA.** Todas as condições valem, sobre o texto normalizado (`normalizar_texto`):

1. Todas as palavras do original aparecem na reescrita, na mesma ordem.
2. A skill aparece na reescrita.
3. A reescrita acrescenta no máximo `LIMITE_DE_PALAVRAS_NOVAS = 8` palavras, contando as da skill.
4. Nenhum número da reescrita está ausente do original, via `numeros_do_texto`.

O limite de 8 palavras é uma heurística minha, sem medição. Ela pode recusar reescritas legítimas que reformulem a frase, e isso é intencional: a prévia é o segundo controle.

### Endpoints de API

| Método e caminho | Descrição |
|---|---|
| `POST /v1/curriculos/encaixes-de-skill` | Novo. Request: `skill`, `experiencias` (`indice`, `cargo`, `empresa`, `responsabilidades`) e os campos de vaga e termos pessoais de `ElucidacaoRequest`. Response: `propostas` (`indice_experiencia`, `indice_responsabilidade`, `original`, `reescrita`). Não persiste nada. Falha da IA devolve 502. |
| `POST /v1/perfil-estruturado/{id}/experiencias/{indice}/adicoes-de-skill` | Novo. Request: `skill` e `substituicoes` (`original`, `nova`). Response: `perfil` e `substituicoes_nao_encontradas`. Com a gravação desligada, devolve o perfil sem mudança. |

**Regras do serviço de propostas (`ProporEncaixeDeSkill`):**

- Sem experiência marcada, ou sem responsabilidades nas marcadas, devolve vazio sem chamar a IA.
- Descarta a proposta cujo índice de experiência ou de responsabilidade não exista, ou que reprove na guarda. O `original` devolvido vem sempre do dado enviado, nunca da IA.
- Mantém no máximo uma proposta por experiência. Falha da IA vira `SugestaoIAIndisponivel`.

**Regras do caso de uso de perfil (`AplicarAdicaoDeSkillNoPerfil`):**

- Valida a mesma guarda para cada substituição, adiciona a skill com `com_skill_na_experiencia` e substitui as responsabilidades encontradas.
- Uma substituição cujo original não existe no perfil entra em `substituicoes_nao_encontradas`, e a skill é gravada mesmo assim.
- Chama `com_tecnologias_das_experiencias()` antes de salvar, para a skill chegar às tecnologias gerais do perfil. Salva uma única vez, então um item inválido não deixa gravação parcial.

Os dois contratos são aditivos e não alteram nenhum endpoint existente.

## Pontos de Integração

- **OpenAI (`ClienteOpenAI`):** um adapter novo. O prompt pede, por experiência, no máximo uma responsabilidade em que a tecnologia caiba naturalmente, a reescrita preservando as palavras do original e `null` quando nenhuma couber. O texto vai anonimizado por `anonimizar_para_envio`.
- **Reavaliação do ATS:** só sob pedido, pelo botão "Reavaliar" do painel (`useAtsDoRascunho`, JOB-0049). `aoAplicado` apenas marca a nota como desatualizada.

## Abordagem de Testes

### Testes Unidade

Segue `testing-rules.md`: classes `TestX`, sem comentários e blocos AAA separados. Mock só para a IA.

- `TestReescritaSoAcrescentaASkill`: tabela de casos (aceita com skill e poucas palavras; recusa sem a skill, com número novo, com palavra do original removida, fora de ordem e acima do limite).
- `TestProporEncaixeDeSkill`: sem chamada de IA sem responsabilidades, descarte de índice inválido, o original vem do dado, uma proposta por experiência e falha da IA.
- `TestEncaixadorDeSkillOpenAIClient`: formato da resposta, `null` sem encaixe, prompt anonimizado.
- `TestPerfilEstruturado`: `com_responsabilidade_substituida` e `tem_responsabilidade`.
- `TestAplicarAdicaoDeSkillNoPerfil`: gravação desligada, original não encontrado, guarda reaplicada, tecnologias gerais atualizadas e salvamento único.
- Routers com fakes: casos felizes, 422 e 502.
- Front (Vitest): `aplicarAdicaoDeSkill` (skill em tecnologias e experiências, substituição por texto, original não encontrado, sem repetir), `PainelAts` (o "+" só em skill), `AdicionarSkillModal` (lacuna real exige confirmação e começa sem marcação, ajuste de redação marca a experiência apontada, aceitar e recusar por experiência, IA indisponível aplica só a skill) e `indice-no-perfil`.

### Testes de Serviço

- E2E (Playwright): dublê da nova porta; fluxo completo com prévia, aceitação e gravação no perfil; confirmação obrigatória na lacuna real; acessibilidade do modal e foco devolvido ao "+".

## Sequenciamento de Desenvolvimento

### Ordem de Construção

1. Guarda e modelos de domínio, com `numeros_do_texto` público (base de tudo, sem I/O).
2. Porta, caso de uso e adapter da proposta, e o endpoint de propostas.
3. Método do agregado, caso de uso e endpoint de gravação no perfil.
4. Front: regra pura, `indice-no-perfil`, cliente de API e tipos.
5. Front: botão "+" e `AdicionarSkillModal`.
6. Dublê de e2e, cenários e acessibilidade.

### Dependências Técnicas

JOB-0049 integrada (painel, `aplicarItens`, gravação no perfil, `useAtsDoRascunho`). Nenhuma infraestrutura nova.

## Monitoramento e Observabilidade

Logging padrão, sem dados pessoais nem texto do currículo.

- `info`: skill adicionada (quantidade de experiências, propostas geradas e aceitas).
- `warning`: proposta descartada pela guarda, com o motivo, e substituição não encontrada no perfil.
- A taxa de propostas descartadas pela guarda mostra se o limite de 8 palavras está apertado.

## Considerações Técnicas

### Decisões Principais

1. **Uma chamada de IA com todas as experiências:** custo e falha em um ponto só. Alternativa rejeitada: uma chamada por experiência, com mais requisições e falha parcial.
2. **Guarda em código, não no prompt:** é a garantia de que a reescrita só acrescenta a tecnologia. O candidato ainda aprova cada proposta na prévia.
3. **A IA escolhe o índice, o código fornece o original:** evita que a IA cite um texto que não existe.
4. **Gravar a substituição no perfil, localizada pelo texto:** cumpre o requisito 17 do PRD e resiste a mudança de ordem entre a proposta e a aplicação. Alternativa rejeitada: gravar só a skill no perfil.
5. **Endpoint próprio de perfil, em vez de estender o da JOB-0049:** substituir texto é outra operação que acrescentar, e o contrato existente fica intacto.

6. **Responsabilidade sem IA e sem endpoint novo (escopo ampliado):** os pontos de destino responsabilidade ganham o "+" com um modal que reaproveita a seleção de experiências e grava pelo endpoint já existente `POST /perfil-estruturado/{id}/experiencias/{indice}/elucidacoes` (JOB-0049). O texto parte do requisito do ATS e é editado pelo candidato, então não há guarda nem proposta de reescrita. A comparação de duplicatas do front passou a ignorar acento e pontuação, como o back-end (`normalizar_texto`).

### Riscos Conhecidos

- **Heurística da guarda:** pode recusar reescritas boas e, mais raramente, aceitar uma frase que insinue algo. Mitigação: a prévia obrigatória e o log da taxa de descarte.
- **Latência da proposta com muitas experiências:** não há medição. Se necessário, limitar a quantidade de experiências por pedido.
- **Texto do perfil diferente do currículo em edição:** o candidato pode ter editado a responsabilidade no formulário. A substituição não é encontrada, e o modal avisa que só a skill foi gravada no perfil.
- **Lacuna da JOB-0049:** `AplicarElucidacaoNoPerfil` grava a skill na experiência, mas não chama `com_tecnologias_das_experiencias()`. As tecnologias gerais do perfil só se atualizam no próximo salvamento da tela de perfil. Esta spec corrige o caso novo; sugiro corrigir o antigo em uma tarefa à parte.

### Conformidade com Padrões

- `code-design-standards.md`: camadas por contexto. `curriculo` não importa `perfil_estruturado`; o caso de uso de perfil importa a guarda de `curriculo.domain`, direção já usada pelo projeto.
- `back-end-general-rules.md`: recursos no plural (`encaixes-de-skill`, `adicoes-de-skill`), validação com Pydantic e contratos existentes intactos. Nenhum desvio.
- `testing-rules.md` e TDD de `general-rules.md`: teste primeiro, por tarefa.
- `AGENTS.md`: KISS e YAGNI (um destino, uma proposta por experiência), Tell Don't Ask nos métodos `com_*`.

### Arquivos relevantes e dependentes

- `src/jobsync/curriculo/domain/{elucidacao,elucidacao_ports}.py`
- `src/jobsync/curriculo/adapters/{prompt_elucidacao,redator_de_elucidacao_openai_client}.py`
- `src/jobsync/curriculo/service_layer/redigir_elucidacao/`
- `src/jobsync/perfil_estruturado/domain/perfil_estruturado.py`
- `src/jobsync/perfil_estruturado/service_layer/aplicar_elucidacao_no_perfil/`
- `src/jobsync/entrypoints/api/dependencies.py`, `routers/{curriculo_router,perfil_estruturado_router}.py`, `schemas/{elucidacao,perfil_estruturado}.py`
- `src/jobsync/tests/e2e/app_e2e.py`
- `frontend/src/features/ajustar-vaga/{PainelAts,ElucidarEMelhorar,RevisaoCurriculoAdaptado,aplicar-elucidacao,guia-ats}.ts|tsx`
- `frontend/src/api/{api-client,http-api-client,tipos,schema.d}.ts`

## Questões em Aberto

1. As propostas começam aceitas ou recusadas na prévia? Proposta: recusadas, para exigir uma ação ativa do candidato. Isso custa cliques; validar na avaliação manual.
2. O limite de 8 palavras novas e a regra de preservar a ordem das palavras precisam de calibração com casos reais.
3. Limitar a quantidade de experiências marcadas por pedido, caso a latência da IA seja alta? Medir antes de decidir.
4. Corrigir a lacuna das tecnologias gerais na JOB-0049: decidido, tarefa 9.0 deste resumo.
