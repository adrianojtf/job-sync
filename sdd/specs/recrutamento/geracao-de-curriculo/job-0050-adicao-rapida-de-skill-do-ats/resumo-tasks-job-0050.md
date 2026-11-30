# Resumo de Tarefas de Implementação da Adição Rápida de Skill do ATS (JOB-0050)

## Tarefas

- [x] 1.0 Domínio: modelos da proposta e a guarda reescrita_so_acrescenta_a_skill
- [x] 2.0 Proposta de encaixe: porta, caso de uso ProporEncaixeDeSkill e adapter da OpenAI
- [x] 3.0 Endpoint POST /v1/curriculos/encaixes-de-skill
- [x] 4.0 Perfil: substituição de responsabilidade e caso de uso AplicarAdicaoDeSkillNoPerfil
- [x] 5.0 Endpoint POST /v1/perfil-estruturado/{id}/experiencias/{indice}/adicoes-de-skill
- [ ] 6.0 Front: cliente de API, tipos, regra pura de aplicação e indice-no-perfil
- [ ] 7.0 Front: botão "+" no PainelAts e AdicionarSkillModal
- [ ] 8.0 E2E: dublê da nova porta, fluxo completo, lacuna real e acessibilidade
- [x] 9.0 Corrigir a gravação das tecnologias gerais em AplicarElucidacaoNoPerfil (JOB-0049)

## Dependências

- Depende da JOB-0049, já integrada na branch (painel do ATS, `aplicarItens`, gravação no perfil e `useAtsDoRascunho`).
- 1.0 e 9.0 não dependem de outra tarefa e podem andar em paralelo.
- 2.0 e 4.0 dependem da 1.0 e podem andar em paralelo.
- 3.0 depende da 2.0. 5.0 depende da 4.0.
- 6.0 depende da 3.0 e da 5.0. 7.0 depende da 6.0. 8.0 depende da 7.0.

## Detalhamento

| # | Título | Complexidade | Dependências | Testes Principais |
|---|--------|--------------|--------------|-------------------|
| 1.0 | Domínio: modelos da proposta e a guarda reescrita_so_acrescenta_a_skill | low | nenhuma | Testes da guarda: aceita com skill e poucas palavras; recusa sem a skill, com número novo, com palavra do original removida, fora de ordem e acima do limite. |
| 2.0 | Proposta de encaixe: porta, caso de uso ProporEncaixeDeSkill e adapter da OpenAI | medium | 1.0 | Testes de `ProporEncaixeDeSkill` e de `EncaixadorDeSkillOpenAIClient`. |
| 3.0 | Endpoint POST /v1/curriculos/encaixes-de-skill | medium | 2.0 | Testes do router de encaixes de skill. |
| 4.0 | Perfil: substituição de responsabilidade e caso de uso AplicarAdicaoDeSkillNoPerfil | medium | 1.0 | Testes de `PerfilEstruturado` e de `AplicarAdicaoDeSkillNoPerfil`. |
| 5.0 | Endpoint POST /v1/perfil-estruturado/{id}/experiencias/{indice}/adicoes-de-skill | medium | 4.0 | Testes do router de adição de skill no perfil. |
| 6.0 | Front: cliente de API, tipos, regra pura de aplicação e indice-no-perfil | medium | 3.0, 5.0 | Vitest de `aplicar-adicao-de-skill`, `indice-no-perfil` e `http-api-client`. |
| 7.0 | Front: botão "+" no PainelAts e AdicionarSkillModal | high | 6.0 | Vitest de `PainelAts`, `AdicionarSkillModal` e `RevisaoCurriculoAdaptado`. |
| 8.0 | E2E: dublê da nova porta, fluxo completo, lacuna real e acessibilidade | medium | 7.0 | Playwright em `frontend/e2e`. |
| 9.0 | Corrigir a gravação das tecnologias gerais em AplicarElucidacaoNoPerfil (JOB-0049) | low | nenhuma | Teste de `AplicarElucidacaoNoPerfil` com as tecnologias gerais. |
