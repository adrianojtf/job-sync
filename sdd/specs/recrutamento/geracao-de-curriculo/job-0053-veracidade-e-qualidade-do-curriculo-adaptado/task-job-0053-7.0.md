# Tarefa 7.0: Prompts e redação: sem métrica inventada, voz e tempo, alocação de conquistas

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Mudar a redação para respeitar as regras de veracidade e dar ao LLM o contexto dos demais cargos.

<requirements>
- Remover "propor métricas plausíveis" de `ajustador_experiencia_openai_client.py`, de `completador_blocos_experiencia_openai_client.py` e de `_instrucao_experiencias` (`ajustador_texto_client.py`).
- Regras de voz (verbo de ação, sem sujeito) e de tempo (presente no cargo atual, passado no encerrado). Skills só as do perfil.
- `AlocadorDeConquistas` atribui cada conquista a um único cargo, por afinidade com a vaga e depois pela posição de origem.
- Cargos da mesma empresa recebem o resumo do outro cargo no prompt, para diferenciar o escopo.
- O resumo profissional cita uma métrica no máximo uma vez e não a copia de um cargo.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [ ] 7.1 Testes vermelhos: prompts sem os trechos proibidos, skill fora do perfil descartada, alocador com empate.
- [ ] 7.2 Implementar alocador e novas regras de prompt.
- [ ] 7.3 Integrar no `AdaptarCurriculoParaVaga` (a ordem de chamadas paralelas não muda).
- [ ] 7.4 Teste de serviço com o perfil de fixture parecido com o da Kron (caso de ouro).
- [ ] 7.5 Refatorar e rodar a regressão.

## Detalhes de Implementação

RF6, RF7, RF8, RF9, RF19, RF20. Techspec: "Resumo Executivo" e "Decisões Principais".

Complexidade: high. Dependências: 5.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [ ] Testes de unidade dos componentes novos e alterados.
- [ ] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/adapters/ajustador_experiencia_openai_client.py`
- `curriculo/adapters/ajustador_texto_client.py`
- `curriculo/adapters/prompt_contexto_vaga.py`
- `perfil_estruturado/adapters/completador_blocos_experiencia_openai_client.py`
- `curriculo/domain/alocador_de_conquistas.py (novo)`
- `curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`
