# Tarefa 8.0: Evidência por significado e anonimização

<critical>Ler `prd-job-0048.md` e `techspec-job-0048-b-ats-ponderado.md` desta pasta antes de iniciar a tarefa.</critical>

## Visão Geral

Buscar evidência por significado para requisitos descritivos, com trechos selecionados, dados pessoais removidos e degradação segura sem Jev.

<requirements>
- `SelecionadorDeTrechos` e `AnonimizadorDeTexto` como Domain Services.
- `AvaliadorDeEvidenciaPort` e adaptador pelo Jev (Noul e Score).
- Faixas iniciais de Noul e trecho de apoio obrigatório para cobertura.
- Sem Jev, requisitos descritivos ficam incertos e o resultado traz alerta.
</requirements>

## Subtarefas

- [x] 8.1 Implementar anonimizador e seletor de trechos.
- [x] 8.2 Criar porta e adaptador de evidência.
- [x] 8.3 Integrar ao `CalcularAtsScore` e à injeção de dependências.

## Detalhes de Implementação

Observações da implementação:

- **Anonimização.** `AnonimizadorDeTexto` (`shared_kernel`) remove e-mail, telefone, links, perfis sociais e o nome do candidato (completo e cada parte, sem partículas), sem tocar em volumes, percentuais, versões e períodos. Os trechos já vão anonimizados ao avaliador; o trecho de apoio mostrado ao usuário é o original.
- **Seleção.** `SelecionadorDeTrechos` pontua as linhas do currículo pelo termo do requisito e equivalentes do catálogo e por palavras em comum (até 3 trechos, 1.200 caracteres). Sem nenhuma sobreposição, por exemplo vaga em português e currículo em inglês, devolve as primeiras linhas informativas para o avaliador julgar por significado.
- **Consulta.** Só para requisito descritivo incerto e para profundidade sólida ou avançada já citada. Limiares iniciais: Noul de 0,75 ou mais cobre com evidência; abaixo de 0,25 é ausente; no meio, incerto. Profundidade sólida exige nível de uso 2 ou mais; avançada, 3 ou mais; senão, cobertura parcial. Sem trecho, nunca há cobertura por evidência.
- **Degradação.** Sem Jev ou em falha, a situação léxica permanece e o resultado traz o aviso `EVIDENCIA_INDISPONIVEL`.
- **Ordem no cálculo.** Casamento léxico, evidência, anos e nota; assim, anos insuficientes rebaixam até o requisito coberto por evidência.
- **Injeção.** `_obter_calcular_ats_score()` liga o `AvaliadorDeEvidenciaJevClient` quando o Jev está configurado. O Streamlit legado segue sem avaliador.
- **Pendente (spec B, questão em aberto).** A extração do PDF ainda envia nome e contato ao GPT, porque precisa deles para preencher os campos; as demais chamadas ao GPT da geração são tratadas na task 10.0.

Seguir `techspec-job-0048-b-ats-ponderado.md` (Tech Spec B). Dependências: 2.0, 7.0. Complexidade: high.

## Critérios de Sucesso

- Nenhum e-mail, telefone ou URL chega ao Jev.
- Sem trecho de apoio, nunca há cobertura.
- Todos os testes existentes continuam passando e o `lint-imports` segue verde.

## Testes da Tarefa

- [x] Testes do anonimizador, do seletor, do adaptador com cliente fake e da degradação.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `src/jobsync/ats_score/`
- `src/jobsync/shared_kernel/domain/`
- `src/jobsync/entrypoints/api/dependencies.py`
