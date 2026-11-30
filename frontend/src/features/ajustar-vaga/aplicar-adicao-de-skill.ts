import type { ExperienciaAdaptadaFormulario } from "../../shared/formulario-curriculo/campos-curriculo";
import { linhasParaTexto, textoParaLinhas } from "../../shared/formulario-curriculo/linhas";
import { aplicarItens, comTecnologia } from "./aplicar-elucidacao";
import type { FormularioRevisao } from "./formulario-revisao";

/** Reescrita de uma responsabilidade que o candidato aceitou na prévia. */
export interface SubstituicaoAceita {
  indiceExperiencia: number;
  original: string;
  nova: string;
}

export interface ResultadoDaAdicaoDeSkill {
  /** Só as experiências que mudaram, pela posição no formulário. */
  experiencias: Map<number, ExperienciaAdaptadaFormulario>;
  /** Presente só quando as competências mudaram. */
  competencias?: FormularioRevisao["competencias"];
  /** Reescritas cujo texto original já não está na experiência do formulário. */
  substituicoesNaoEncontradas: SubstituicaoAceita[];
}

const normalizar = (texto: string) =>
  texto
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/**
 * Aplica a adição rápida de uma skill do ATS (JOB-0050): a skill entra em cada experiência marcada e nas
 * competências, e cada reescrita aceita troca a responsabilidade original, localizada pelo texto (a
 * posição pode ter mudado desde a proposta). Sem experiência marcada, entra só nas competências.
 */
export function aplicarAdicaoDeSkill(
  formulario: FormularioRevisao,
  skill: string,
  indicesMarcados: number[],
  substituicoes: SubstituicaoAceita[],
): ResultadoDaAdicaoDeSkill {
  let atual = formulario;
  for (const indice of indicesMarcados) {
    const alteracoes = aplicarItens(atual, indice, [{ destino: "SKILL", texto: skill }]);
    atual = {
      ...atual,
      experiencias: atual.experiencias.map((experiencia, posicao) =>
        posicao === indice && alteracoes.experiencia ? alteracoes.experiencia : experiencia,
      ),
      competencias: alteracoes.competencias ?? atual.competencias,
    };
  }
  if (indicesMarcados.length === 0) {
    atual = { ...atual, competencias: comTecnologia(atual.competencias, skill) };
  }

  const naoEncontradas: SubstituicaoAceita[] = [];
  for (const substituicao of substituicoes) {
    const experiencia = atual.experiencias[substituicao.indiceExperiencia];
    const linhas = experiencia ? textoParaLinhas(experiencia.responsabilidades) : [];
    const posicao = linhas.findIndex(
      (linha) => normalizar(linha) === normalizar(substituicao.original),
    );
    if (!experiencia || posicao < 0) {
      naoEncontradas.push(substituicao);
      continue;
    }
    const novasLinhas = linhas.map((linha, i) =>
      i === posicao ? substituicao.nova.trim() : linha,
    );
    atual = {
      ...atual,
      experiencias: atual.experiencias.map((candidata, i) =>
        i === substituicao.indiceExperiencia
          ? { ...candidata, responsabilidades: linhasParaTexto(novasLinhas) }
          : candidata,
      ),
    };
  }

  const alteradas = new Map<number, ExperienciaAdaptadaFormulario>();
  atual.experiencias.forEach((experiencia, indice) => {
    if (JSON.stringify(experiencia) !== JSON.stringify(formulario.experiencias[indice])) {
      alteradas.set(indice, experiencia);
    }
  });
  const competenciasMudaram =
    JSON.stringify(atual.competencias) !== JSON.stringify(formulario.competencias);
  return {
    experiencias: alteradas,
    ...(competenciasMudaram && { competencias: atual.competencias }),
    substituicoesNaoEncontradas: naoEncontradas,
  };
}
