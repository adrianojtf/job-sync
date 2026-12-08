import type {
  ExperienciaParaIA,
  PerfilEstruturado,
  PerfilEstruturadoEntrada,
} from "../../api/tipos";
import {
  EXPERIENCIA_VAZIA,
  type DadosPessoaisFormulario,
  type ExperienciaFormulario,
} from "../../shared/formulario-curriculo/campos-curriculo";
import { linhasParaTexto, textoParaLinhas } from "../../shared/formulario-curriculo/linhas";

export type NivelIdioma = "BASICO" | "INTERMEDIARIO" | "AVANCADO" | "FLUENTE" | "NATIVO";

export const NIVEIS_IDIOMA: { valor: NivelIdioma; rotulo: string }[] = [
  { valor: "BASICO", rotulo: "Básico" },
  { valor: "INTERMEDIARIO", rotulo: "Intermediário" },
  { valor: "AVANCADO", rotulo: "Avançado" },
  { valor: "FLUENTE", rotulo: "Fluente" },
  { valor: "NATIVO", rotulo: "Nativo" },
];

export type OrigemSkill = "INFORMADA" | "EXTRAIDA" | "ADICIONADA_ATS";
export type TipoExperiencia = "EMPREGO" | "PROJETO_PESSOAL";
export type NivelCefr = "A1" | "A2" | "B1" | "B2" | "C1" | "C2";

export const NIVEIS_CEFR: { valor: NivelCefr | ""; rotulo: string }[] = [
  { valor: "", rotulo: "Não informado" },
  ...(["A1", "A2", "B1", "B2", "C1", "C2"] as const).map((valor) => ({ valor, rotulo: valor })),
];

export const TIPOS_EXPERIENCIA: { valor: TipoExperiencia; rotulo: string }[] = [
  { valor: "EMPREGO", rotulo: "Emprego" },
  { valor: "PROJETO_PESSOAL", rotulo: "Projeto pessoal" },
];

const chaveDaSkill = (nome: string) => nome.trim().toLowerCase();

export type OrigemConquista = "MANUAL" | "RESPOSTA_PERGUNTA" | "ELUCIDACAO_ATS";

/** Conquista do banco da experiência (JOB-0042); a origem é preservada ao editar o texto. */
export interface ConquistaFormulario {
  texto: string;
  origem: OrigemConquista;
}

/**
 * Experiência do perfil (JOB-0045): os quatro blocos e a descrição em texto livre, que só resta
 * nos perfis antigos. `conquistas` é o banco de conquistas, as "Principais realizações".
 * As responsabilidades ficam em um texto, uma por linha; as skills, em tags.
 */
export interface ExperienciaPerfilFormulario extends ExperienciaFormulario {
  contexto: string;
  responsabilidades: string;
  conquistas: ConquistaFormulario[];
  skills: string[];
  /** Origem de cada skill, por nome em minúsculas: preservada ao editar as tags (JOB-0053). */
  origem_das_skills: Record<string, OrigemSkill>;
  tipo: TipoExperiencia;
  produtos: string[];
}

export const EXPERIENCIA_PERFIL_VAZIA: ExperienciaPerfilFormulario = {
  ...EXPERIENCIA_VAZIA,
  contexto: "",
  responsabilidades: "",
  conquistas: [],
  skills: [],
  origem_das_skills: {},
  tipo: "EMPREGO",
  produtos: [],
};

/** Indica se a experiência tem algum dos quatro blocos preenchido. */
export function temBlocos(experiencia: ExperienciaPerfilFormulario): boolean {
  return (
    experiencia.contexto.trim() !== "" ||
    textoParaLinhas(experiencia.responsabilidades).length > 0 ||
    experiencia.conquistas.some((conquista) => conquista.texto.trim() !== "") ||
    experiencia.skills.length > 0
  );
}

/** Experiência no formato antigo: só a descrição em texto livre, sem nenhum bloco. */
export function ehLegada(experiencia: ExperienciaPerfilFormulario): boolean {
  return experiencia.descricao.trim() !== "" && !temBlocos(experiencia);
}

/** Dados da experiência no formato antigo (sem blocos): o que a sugestão da descrição recebe. */
export function experienciaDaDescricao(
  experiencia: ExperienciaPerfilFormulario,
): ExperienciaFormulario {
  return {
    empresa: experiencia.empresa,
    cargo: experiencia.cargo,
    periodo: experiencia.periodo,
    descricao: experiencia.descricao,
  };
}

/** Experiência com a descrição e os quatro blocos: o que as sugestões e a avaliação de IA recebem. */
export function experienciaParaIA(experiencia: ExperienciaPerfilFormulario): ExperienciaParaIA {
  return {
    empresa: experiencia.empresa,
    cargo: experiencia.cargo,
    periodo: experiencia.periodo,
    descricao: experiencia.descricao,
    contexto: experiencia.contexto.trim(),
    responsabilidades: textoParaLinhas(experiencia.responsabilidades),
    conquistas: experiencia.conquistas.map((conquista) => conquista.texto.trim()).filter(Boolean),
    skills: experiencia.skills,
  };
}

/** Texto dos quatro blocos, um item por linha: o que o painel da sugestão compara e mostra. */
export function textoDosBlocos(experiencia: ExperienciaPerfilFormulario): string {
  const ia = experienciaParaIA(experiencia);
  return [
    ...(ia.responsabilidades ?? []),
    ...(ia.conquistas ?? []),
    ia.contexto ?? "",
    (ia.skills ?? []).join(", "),
  ]
    .filter((linha) => linha !== "")
    .join("\n");
}

/** Estado do formulário de Meu perfil: as tecnologias gerais ficam como lista de tags, na ordem do currículo. */
export interface FormularioPerfil extends DadosPessoaisFormulario {
  experiencias: ExperienciaPerfilFormulario[];
  formacoes: { instituicao: string; curso: string; periodo: string }[];
  certificacoes: { nome: string; instituicao: string; ano: string }[];
  idiomas: { idioma: string; nivel: string; nivel_cefr: NivelCefr | "" }[];
  titulo_profissional: string;
  telefone: string;
  cidade: string;
  uf: string;
  tecnologias: string[];
  /** Se o conteúdo novo aprovado na edição guiada por ATS também é gravado no perfil (JOB-0049). */
  gravar_elucidacoes_no_perfil: boolean;
}

export const FORMACAO_VAZIA = { instituicao: "", curso: "", periodo: "" };
export const CERTIFICACAO_VAZIA = { nome: "", instituicao: "", ano: "" };
export const IDIOMA_VAZIO = { idioma: "", nivel: "INTERMEDIARIO", nivel_cefr: "" as const };

export function perfilParaFormulario(perfil: PerfilEstruturado | null): FormularioPerfil {
  return {
    nome_completo: perfil?.nome_completo ?? "",
    email: perfil?.email ?? "",
    linkedin: perfil?.linkedin ?? "",
    resumo_profissional: perfil?.resumo_profissional ?? "",
    experiencias: (perfil?.experiencias ?? []).map((item) => ({
      empresa: item.empresa,
      cargo: item.cargo,
      periodo: item.periodo,
      descricao: item.descricao,
      contexto: item.contexto ?? "",
      responsabilidades: linhasParaTexto(item.responsabilidades ?? []),
      conquistas: (item.conquistas ?? []).map((conquista) => ({
        texto: conquista.texto,
        origem: conquista.origem ?? "MANUAL",
      })),
      skills: (item.skills ?? []).map((skill) => skill.nome),
      origem_das_skills: Object.fromEntries(
        (item.skills ?? []).map((skill) => [chaveDaSkill(skill.nome), skill.origem ?? "EXTRAIDA"]),
      ),
      tipo: item.tipo ?? "EMPREGO",
      produtos: [...(item.produtos ?? [])],
    })),
    formacoes: (perfil?.formacoes ?? []).map((item) => ({ ...item })),
    certificacoes: (perfil?.certificacoes ?? []).map((item) => ({ ...item })),
    idiomas: (perfil?.idiomas ?? []).map((item) => ({
      idioma: item.idioma,
      nivel: item.nivel,
      nivel_cefr: item.nivel_cefr ?? "",
    })),
    titulo_profissional: perfil?.titulo_profissional ?? "",
    telefone: perfil?.contato?.telefone ?? "",
    cidade: perfil?.contato?.cidade ?? "",
    uf: perfil?.contato?.uf ?? "",
    tecnologias: [...(perfil?.tecnologias ?? [])],
    gravar_elucidacoes_no_perfil: perfil?.gravar_elucidacoes_no_perfil ?? true,
  };
}

function aparar<T extends object>(item: T): T {
  return Object.fromEntries(
    Object.entries(item).map(([chave, valor]) => [
      chave,
      typeof valor === "string" ? valor.trim() : valor,
    ]),
  ) as T;
}

export function formularioParaEntrada(
  formulario: FormularioPerfil,
  perfilIdentificador: string,
): PerfilEstruturadoEntrada {
  return {
    perfil_identificador: perfilIdentificador,
    nome_completo: formulario.nome_completo.trim(),
    email: formulario.email.trim(),
    linkedin: formulario.linkedin.trim(),
    resumo_profissional: formulario.resumo_profissional.trim(),
    experiencias: formulario.experiencias.map((experiencia) => ({
      empresa: experiencia.empresa.trim(),
      cargo: experiencia.cargo.trim(),
      periodo: experiencia.periodo.trim(),
      descricao: experiencia.descricao.trim(),
      contexto: experiencia.contexto.trim(),
      responsabilidades: textoParaLinhas(experiencia.responsabilidades),
      conquistas: experiencia.conquistas
        .map((conquista) => ({ texto: conquista.texto.trim(), origem: conquista.origem }))
        .filter((conquista) => conquista.texto !== ""),
      skills: experiencia.skills.map((nome) => ({
        nome,
        origem: experiencia.origem_das_skills[chaveDaSkill(nome)] ?? "INFORMADA",
      })),
      tipo: experiencia.tipo,
      produtos: experiencia.produtos,
    })),
    formacoes: formulario.formacoes.map(aparar),
    certificacoes: formulario.certificacoes.map(aparar),
    idiomas: formulario.idiomas.map((idioma) => ({
      idioma: idioma.idioma.trim(),
      nivel: idioma.nivel,
      nivel_cefr: idioma.nivel_cefr === "" ? null : idioma.nivel_cefr,
    })),
    titulo_profissional: formulario.titulo_profissional.trim(),
    contato: {
      telefone: formulario.telefone.trim(),
      cidade: formulario.cidade.trim(),
      uf: formulario.uf.trim().toUpperCase(),
    },
    tecnologias: formulario.tecnologias.map((tecnologia) => tecnologia.trim()).filter(Boolean),
    gravar_elucidacoes_no_perfil: formulario.gravar_elucidacoes_no_perfil,
  };
}
