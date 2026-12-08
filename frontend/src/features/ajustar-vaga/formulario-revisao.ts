import type { ExperienciaAdaptada, RascunhoCurriculoAdaptado } from "../../api/tipos";
import type {
  CategoriaFormulario,
  DadosPessoaisFormulario,
  ExperienciaAdaptadaFormulario,
  ExperienciaFormulario,
} from "../../shared/formulario-curriculo/campos-curriculo";
import { categoriasDeTexto } from "../../shared/formulario-curriculo/competencias";
import { linhasParaTexto, textoParaLinhas } from "../../shared/formulario-curriculo/linhas";
import type { CurriculoAtual } from "../../shared/formulario-curriculo/use-sugestoes";

type SecaoRascunho = RascunhoCurriculoAdaptado["secoes"][number];
export type TipoSecao = SecaoRascunho["tipo"];

/**
 * Seções de texto editáveis na revisão, na ordem de exibição do cadastro. As tecnologias não
 * entram: viram as competências por categoria e tag (JOB-0041).
 */
export const ORDEM_SECOES_TEXTO: TipoSecao[] = [
  "EXPERIENCIAS",
  "FORMACAO",
  "CERTIFICACOES",
  "IDIOMAS",
];

const TITULO_PERFIL_PADRAO = "Perfil";
const TITULO_COMPETENCIAS_PADRAO = "Competências";

/**
 * Estado do formulário de revisão: o resumo (seção PERFIL) fica nos dados pessoais, como no
 * cadastro; as experiências ficam estruturadas quando a fonte é o perfil; o resto é texto.
 */
export interface FormularioRevisao extends DadosPessoaisFormulario {
  /** Título sob o nome (JOB-0053): o que o usuário confirma antes do PDF. */
  titulo: string;
  experiencias: ExperienciaAdaptadaFormulario[];
  competencias: CategoriaFormulario[];
  secoes: SecaoRascunho[];
}

export function rascunhoParaFormulario(rascunho: RascunhoCurriculoAdaptado): FormularioRevisao {
  return {
    nome_completo: rascunho.nome_completo,
    email: rascunho.email ?? "",
    linkedin: rascunho.linkedin ?? "",
    titulo: rascunho.titulo ?? "",
    resumo_profissional: secaoPerfil(rascunho)?.conteudo ?? "",
    experiencias: (rascunho.experiencias ?? []).map(experienciaAdaptadaParaFormulario),
    competencias: competenciasDoRascunho(rascunho),
    secoes: ORDEM_SECOES_TEXTO.flatMap((tipo) =>
      rascunho.secoes.filter((secao) => secao.tipo === tipo).map((secao) => ({ ...secao })),
    ),
  };
}

/** Monta o rascunho revisado; seções em branco seguem vazias e o backend as descarta. */
export function formularioParaRascunho(
  formulario: FormularioRevisao,
  original: RascunhoCurriculoAdaptado,
): RascunhoCurriculoAdaptado {
  return {
    ...original,
    nome_completo: formulario.nome_completo.trim(),
    email: formulario.email.trim(),
    linkedin: formulario.linkedin.trim(),
    titulo: formulario.titulo.trim(),
    secoes: [
      {
        tipo: "PERFIL",
        titulo: tituloSecaoPerfil(original),
        conteudo: formulario.resumo_profissional.trim(),
      },
      ...formulario.secoes.map((secao) => ({ ...secao, conteudo: secao.conteudo.trim() })),
    ],
    experiencias:
      original.experiencias == null
        ? null
        : formulario.experiencias.map(formularioParaExperienciaAdaptada),
    competencias: formulario.competencias
      .filter((categoria) => categoria.nome.trim() !== "" && categoria.tags.length > 0)
      .map((categoria) => ({ nome: categoria.nome.trim(), tags: categoria.tags })),
    titulo_competencias: tituloCompetencias(original),
  };
}

/**
 * Competências do rascunho: as categorias da API ou, quando a fonte ainda traz as tecnologias em
 * texto ("Rótulo: a, b"), as categorias lidas desse texto.
 */
export function competenciasDoRascunho(rascunho: RascunhoCurriculoAdaptado): CategoriaFormulario[] {
  if (rascunho.competencias != null) {
    return rascunho.competencias.map((categoria) => ({
      nome: categoria.nome,
      tags: [...categoria.tags],
    }));
  }
  const tecnologias = secaoTecnologias(rascunho);
  return tecnologias ? categoriasDeTexto(tecnologias.conteudo) : [];
}

/** Título da seção de competências; o padrão vale quando a IA não devolveu o título. */
export function tituloCompetencias(rascunho: RascunhoCurriculoAdaptado): string {
  return (
    rascunho.titulo_competencias ?? secaoTecnologias(rascunho)?.titulo ?? TITULO_COMPETENCIAS_PADRAO
  );
}

function secaoTecnologias(rascunho: RascunhoCurriculoAdaptado): SecaoRascunho | undefined {
  return rascunho.secoes.find((secao) => secao.tipo === "TECNOLOGIAS");
}

/**
 * Experiências e competências como estão no formulário, com as edições não salvas, para a IA
 * refazer o resumo a partir delas. Categorias sem nome ou sem tags ficam de fora.
 */
export function curriculoAtualDoFormulario(formulario: FormularioRevisao): CurriculoAtual {
  return {
    experiencias: (formulario.experiencias ?? []).map(formularioParaExperienciaAdaptada),
    competencias: (formulario.competencias ?? [])
      .filter((categoria) => categoria.nome.trim() !== "" && categoria.tags.length > 0)
      .map((categoria) => ({ nome: categoria.nome.trim(), tags: categoria.tags })),
  };
}

/** Título da seção de resumo do rascunho; o padrão vale quando a IA não devolveu o resumo. */
export function tituloSecaoPerfil(rascunho: RascunhoCurriculoAdaptado): string {
  return secaoPerfil(rascunho)?.titulo ?? TITULO_PERFIL_PADRAO;
}

function secaoPerfil(rascunho: RascunhoCurriculoAdaptado): SecaoRascunho | undefined {
  return rascunho.secoes.find((secao) => secao.tipo === "PERFIL");
}

/** Cada linha do texto é uma conquista; linhas em branco e espaços nas pontas são ignorados. */
export const linhasParaConquistas = textoParaLinhas;

export const conquistasParaLinhas = linhasParaTexto;

/** Leva uma experiência da API para o formulário, com as conquistas em linhas de texto. */
export function experienciaAdaptadaParaFormulario(
  experiencia: ExperienciaAdaptada,
): ExperienciaAdaptadaFormulario {
  return {
    cargo: experiencia.cargo ?? "",
    empresa: experiencia.empresa ?? "",
    periodo: experiencia.periodo ?? "",
    contexto: experiencia.contexto ?? "",
    responsabilidades: linhasParaTexto(experiencia.responsabilidades ?? []),
    conquistas: conquistasParaLinhas(experiencia.conquistas ?? []),
    skills: [...(experiencia.skills ?? [])],
  };
}

/** Devolve a experiência editada ao formato da API, com textos aparados e conquistas em lista. */
export function formularioParaExperienciaAdaptada(
  formulario: ExperienciaAdaptadaFormulario,
): ExperienciaAdaptada {
  return {
    cargo: formulario.cargo.trim(),
    empresa: formulario.empresa.trim(),
    periodo: formulario.periodo.trim(),
    conquistas: linhasParaConquistas(formulario.conquistas),
    contexto: formulario.contexto.trim(),
    responsabilidades: textoParaLinhas(formulario.responsabilidades),
    skills: formulario.skills,
  };
}

/**
 * Texto que o avaliador recebe: responsabilidades e conquistas em bullets, o contexto e as skills,
 * sem cabeçalho nem rótulo.
 * Espelha `ExperienciaAdaptada.para_avaliacao` do backend; os testes dos dois lados usam os
 * mesmos exemplos para não divergirem.
 */
export function descricaoParaAvaliacao(formulario: ExperienciaAdaptadaFormulario): string {
  const linhas = [
    ...textoParaLinhas(formulario.responsabilidades),
    ...linhasParaConquistas(formulario.conquistas),
  ].map((item) => `- ${item}`);
  if (formulario.contexto.trim() !== "") linhas.push(formulario.contexto.trim());
  if (formulario.skills.length > 0) linhas.push(formulario.skills.join(", "));
  return linhas.join("\n");
}

/** Experiência no formato do modal "Avaliar", com a descrição composta. */
export function experienciaAdaptadaParaAvaliacao(
  formulario: ExperienciaAdaptadaFormulario,
): ExperienciaFormulario {
  return {
    empresa: formulario.empresa,
    cargo: formulario.cargo,
    periodo: formulario.periodo,
    descricao: descricaoParaAvaliacao(formulario),
  };
}
