import type { AvaliacaoDescricaoVaga } from "../../api/tipos";
import { ScoreDimensions } from "../../shared/ui/ScoreDimensions";
import estilos from "./Resultados.module.css";

type Informacoes = NonNullable<AvaliacaoDescricaoVaga["informacoes"]>;

function rotuloDaInformacao(nome: string, informada: boolean, feminino = false): string {
  const situacao = informada ? "informad" : "não informad";
  return `${nome}: ${situacao}${feminino ? "a" : "o"}`;
}

function InformacoesDoAnuncio({ informacoes }: { informacoes: Informacoes }) {
  return (
    <>
      <h3 className={estilos.subtitulo}>Informações do anúncio</h3>
      <ul className={estilos.lista}>
        <li>{rotuloDaInformacao("Senioridade", informacoes.senioridade.informada, true)}</li>
        <li>{rotuloDaInformacao("Modalidade", informacoes.modalidade.informada, true)}</li>
        <li>{rotuloDaInformacao("Tipo de contrato", informacoes.tipo_de_contrato.informada)}</li>
      </ul>
    </>
  );
}

/**
 * Score da descrição da vaga, as dimensões do Jev (JOB-0013) e, quando a avaliação os traz, os
 * sinais de alerta e o que o anúncio informa (JOB-0048). Nos sinais, nota baixa é o alerta.
 */
export function AvaliacaoVagaResultado({ avaliacao }: { avaliacao: AvaliacaoDescricaoVaga }) {
  const dimensoes = [
    { nome: "Completude", ...avaliacao.completude },
    { nome: "Clareza", ...avaliacao.clareza },
    { nome: "Relevância", ...avaliacao.relevancia },
    { nome: "Inclusão", ...avaliacao.inclusao },
  ];
  if (avaliacao.exigencias_proporcionais) {
    dimensoes.push({ nome: "Exigências proporcionais", ...avaliacao.exigencias_proporcionais });
  }
  if (avaliacao.descricao_especifica) {
    dimensoes.push({ nome: "Descrição específica", ...avaliacao.descricao_especifica });
  }
  return (
    <>
      <ScoreDimensions
        score={avaliacao.score}
        legenda="Qualidade da descrição, estimativa de 0 a 100"
        dimensoes={dimensoes}
      />
      {avaliacao.informacoes && <InformacoesDoAnuncio informacoes={avaliacao.informacoes} />}
    </>
  );
}
