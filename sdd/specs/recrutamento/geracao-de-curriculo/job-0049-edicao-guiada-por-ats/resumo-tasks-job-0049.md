# Resumo de Tarefas de Implementação da Edição Guiada por ATS (JOB-0049)

## Tarefas

- [x] 1.0 Domínio: AchadoAts, enums de destino e evidência e SugestoesAts.achados
- [x] 2.0 ATS gera e propaga os achados (GerarSugestoesAtsClient e AnalisarAtsVaga)
- [x] 3.0 API do ATS: campo curriculo_em_edicao e achados na resposta
- [x] 4.0 Perfil: campo gravar_elucidacoes_no_perfil, métodos com_* e persistência
- [x] 5.0 Elucidação no back-end: portas, serviços, adapters, guarda de números e dois endpoints
- [x] 6.0 Gravação da elucidação no perfil: caso de uso e endpoint
- [x] 7.0 Front: remover a etapa de perguntas, hook do ATS do rascunho e PainelAts
- [x] 8.0 Front: ElucidarEMelhorar no resumo, nas experiências e nas competências
- [ ] 9.0 Front: configuração de gravação no perfil
- [ ] 10.0 E2E do fluxo completo e acessibilidade

## Dependências

- Depende da JOB-0048 (ATS ponderado) e da JOB-0045 (blocos por experiência), já integradas na branch.
- 1.0 e 4.0 não dependem de outra tarefa e podem andar em paralelo.
- 2.0 e 5.0 dependem da 1.0. 3.0 depende da 2.0. 6.0 depende da 4.0 e da 5.0.
- 7.0 depende da 3.0. 8.0 depende da 5.0, 6.0 e 7.0. 9.0 depende da 4.0.
- 10.0 depende da 8.0 e da 9.0.

## Detalhamento

| # | Título | Complexidade | Dependências | Testes Principais |
|---|--------|--------------|--------------|-------------------|
| 1.0 | Domínio: AchadoAts, enums de destino e evidência e SugestoesAts.achados | low | nenhuma | Testes de `AchadoAts` e de `SugestoesAts`. |
| 2.0 | ATS gera e propaga os achados (GerarSugestoesAtsClient e AnalisarAtsVaga) | medium | 1.0 | Testes do `GerarSugestoesAtsClient`, da porta e de `AnalisarAtsVaga`. |
| 3.0 | API do ATS: campo curriculo_em_edicao e achados na resposta | medium | 2.0 | Testes dos routers e dos schemas. |
| 4.0 | Perfil: campo gravar_elucidacoes_no_perfil, métodos com_* e persistência | medium | nenhuma | Testes de `PerfilEstruturado` e dos casos de uso de salvar e buscar. |
| 5.0 | Elucidação no back-end: portas, serviços, adapters, guarda de números e dois endpoints | high | 1.0 | Testes dos serviços, dos adapters (cliente OpenAI falso) e dos routers. |
| 6.0 | Gravação da elucidação no perfil: caso de uso e endpoint | medium | 4.0, 5.0 | Testes de `AplicarElucidacaoNoPerfil` e do router. |
| 7.0 | Front: remover a etapa de perguntas, hook do ATS do rascunho e PainelAts | high | 3.0 | Vitest de hook, painel, página e revisão. |
| 8.0 | Front: ElucidarEMelhorar no resumo, nas experiências e nas competências | high | 5.0, 6.0, 7.0 | Vitest de `ElucidarEMelhorar`, `use-elucidacao` e `RevisaoCurriculoAdaptado`. |
| 9.0 | Front: configuração de gravação no perfil | low | 4.0 | Vitest de `PerfilPage` e `formulario-perfil`. |
| 10.0 | E2E do fluxo completo e acessibilidade | medium | 8.0, 9.0 | Playwright em `frontend/e2e`. |
