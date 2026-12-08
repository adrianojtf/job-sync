# Tarefa 9.0: Título, orçamento de tamanho e projeto pessoal

<critical>Ler os arquivos de prd.md e techspec.md desta pasta, se você não ler esses arquivos sua tarefa será invalidada</critical>

## Visão Geral

Enquadrar o currículo: título sob o nome, tamanho controlado e projeto pessoal sinalizado.

<requirements>
- `TituloDoCurriculo` deriva o título do cargo-alvo e da senioridade, nunca de cargo não exercido. Editável na revisão; o usuário confirma antes do PDF.
- `OrcamentoDeCurriculo` limita itens por experiência segundo antiguidade e relevância. Meta inicial de 2 páginas, constantes nomeadas e a calibrar.
- Experiência `PROJETO_PESSOAL` é sinalizada e comprimida quando pouco relevante. A ordem cronológica não muda.
- Testes seguem `.windsurf/rules/testing-rules.md` (TDD, Arrange/Act/Assert).
</requirements>

## Subtarefas

- [x] 9.1 Testes vermelhos de título, orçamento e projeto pessoal.
- [x] 9.2 Implementar os domínios e integrar no serviço de adaptação.
- [x] 9.3 Campo de título na revisão e no cabeçalho do PDF; Vitest.
- [x] 9.4 Refatorar e rodar a regressão.

## Registro da execução

- `TituloDoCurriculo`: usa o cargo-alvo só quando um cargo exercido o contém (comparação por palavras, sem caixa nem acento). Remove do alvo a senioridade que nenhum cargo exercido equivalente traz. Sem respaldo, usa o título do perfil e depois o cargo mais recente; sem dado nenhum, fica vazio. A senioridade não é derivada de anos de experiência (decisão: o sistema não infere dado do usuário).
- Limitação: a comparação é por palavras do mesmo idioma. "Backend Developer" não equivale a "Desenvolvedor Backend"; nesse caso o título cai no do perfil.
- `OrcamentoDeCurriculo`: limites de itens (conquistas e depois responsabilidades) por posição: 8 no cargo mais recente, 6 no segundo e no terceiro, 4 nos demais e 2 no projeto pessoal sem relação com a vaga. São estimativas a calibrar; não medi o tamanho real do PDF em páginas.
- Projeto pessoal: a pendência de atenção (task 5.0) o sinaliza e o orçamento o comprime. A ordem cronológica não muda.
- O título aparece na revisão num campo editável sempre visível ("Título sob o nome"), fora do cartão recolhido. A confirmação é o envio do formulário com o campo à vista; não há um passo separado.
- PDF: o título sai logo abaixo do nome, antes da linha de contato. Os metadados do PDF, o idioma dos períodos e o contato (RF21, RF25 a RF27) são da task 1.0, já concluída; a 10.0 não os toca.
- Fonte em PDF (sem perfil estruturado): não há cargos exercidos conhecidos, então o título fica vazio em vez de ser inventado.

## Detalhes de Implementação

RF22, RF23, RF24. Techspec: "Decisões Principais" (título, ordem cronológica).

Complexidade: medium. Dependências: 5.0.

## Critérios de Sucesso

- Cada requisito da tarefa tem teste que falhava antes da implementação.
- Nenhuma falha nova em relação à linha de base da suíte; `lint-imports` mantém os contratos.
- Nenhum texto de currículo em log.

## Testes da Tarefa

- [x] Testes de unidade dos componentes novos e alterados.
- [x] Regressão: suíte do contexto afetado.

<critical>SEMPRE EXECUTE OS TESTES DA TAREFA ANTES DE CONSIDERÁ-LA FINALIZADA</critical>

## Arquivos relevantes

- `curriculo/domain/titulo_do_curriculo.py (novo)`
- `curriculo/domain/orcamento_de_curriculo.py (novo)`
- `curriculo/service_layer/adaptar_curriculo_para_vaga/service.py`
- `curriculo/adapters/gerador_pdf_client.py`
- `frontend/src/features/ajustar-vaga/RevisaoCurriculoAdaptado.tsx`
