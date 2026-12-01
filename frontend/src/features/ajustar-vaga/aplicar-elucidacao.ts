import type { ItemElucidado } from "../../api/tipos";
import type { ExperienciaAdaptadaFormulario } from "../../shared/formulario-curriculo/campos-curriculo";
import { adicionarTags, CATEGORIA_PADRAO } from "../../shared/formulario-curriculo/competencias";
import { linhasParaTexto, textoParaLinhas } from "../../shared/formulario-curriculo/linhas";
import type { FormularioRevisao } from "./formulario-revisao";

/** Onde os itens aprovados entram: uma experiência (pela posição no formulário) ou o resumo. */
export type AlvoDaElucidacao = number | "resumo";

/** Só o que mudou; o que não aparece fica como está no formulário. */
export interface AlteracoesDaElucidacao {
  resumo_profissional?: string;
  experiencia?: ExperienciaAdaptadaFormulario;
  competencias?: FormularioRevisao["competencias"];
}

/** Sem caixa, acento nem pontuação, como a comparação do back-end (`normalizar_texto`). */
export const normalizar = (texto: string) =>
  texto
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

export const mesmoTexto = (a: string, b: string) => normalizar(a) === normalizar(b);

function acrescentarLinha(linhas: string, texto: string): string {
  const existentes = textoParaLinhas(linhas);
  return existentes.some((linha) => mesmoTexto(linha, texto))
    ? linhas
    : linhasParaTexto([...existentes, texto]);
}

function acrescentarAoResumo(resumo: string, texto: string): string {
  return resumo.toLowerCase().includes(texto.toLowerCase())
    ? resumo
    : `${resumo.trim()} ${texto}`.trim();
}

/**
 * Aplica os itens aprovados ao formulário de revisão (JOB-0049), sem repetir o que já existe.
 * Responsabilidades e conquistas entram em uma nova linha, o contexto é substituído e a skill entra
 * na experiência e, se ainda não estiver, nas competências. No resumo, cada item vira uma frase.
 */
export function aplicarItens(
  formulario: FormularioRevisao,
  alvo: AlvoDaElucidacao,
  itens: Pick<ItemElucidado, "destino" | "texto">[],
): AlteracoesDaElucidacao {
  const preenchidos = itens
    .map((item) => ({ ...item, texto: item.texto.trim() }))
    .filter((item) => item.texto);
  if (alvo === "resumo") {
    const resumo = preenchidos.reduce(
      (atual, item) => acrescentarAoResumo(atual, item.texto),
      formulario.resumo_profissional,
    );
    return resumo === formulario.resumo_profissional ? {} : { resumo_profissional: resumo };
  }
  const original = formulario.experiencias[alvo];
  if (!original) return {};

  let experiencia = original;
  let competencias = formulario.competencias;
  for (const { destino, texto } of preenchidos) {
    if (destino === "RESPONSABILIDADE") {
      experiencia = {
        ...experiencia,
        responsabilidades: acrescentarLinha(experiencia.responsabilidades, texto),
      };
    } else if (destino === "CONQUISTA") {
      experiencia = { ...experiencia, conquistas: acrescentarLinha(experiencia.conquistas, texto) };
    } else if (destino === "CONTEXTO") {
      experiencia = { ...experiencia, contexto: texto };
    } else {
      experiencia = { ...experiencia, skills: adicionarTags(experiencia.skills, [texto]) };
      competencias = comTecnologia(competencias, texto);
    }
  }
  return {
    ...(JSON.stringify(experiencia) !== JSON.stringify(original) && { experiencia }),
    ...(competencias !== formulario.competencias && { competencias }),
  };
}

export function comTecnologia(
  categorias: FormularioRevisao["competencias"],
  tecnologia: string,
): FormularioRevisao["competencias"] {
  const presente = categorias.some((categoria) =>
    categoria.tags.some((tag) => mesmoTexto(tag, tecnologia)),
  );
  if (presente) return categorias;
  const indice = categorias.findIndex((categoria) => categoria.nome === CATEGORIA_PADRAO);
  if (indice < 0) return [...categorias, { nome: CATEGORIA_PADRAO, tags: [tecnologia] }];
  return categorias.map((categoria, posicao) =>
    posicao === indice
      ? { ...categoria, tags: adicionarTags(categoria.tags, [tecnologia]) }
      : categoria,
  );
}
