import type { PerfilEstruturado } from "../../api/tipos";
import {
  ehLegada,
  experienciaParaIA,
  formularioParaEntrada,
  temBlocos,
  textoDosBlocos,
  perfilParaFormulario,
  type FormularioPerfil,
} from "./formulario-perfil";

const perfil: PerfilEstruturado = {
  perfil_identificador: "adriano",
  nome_completo: "Adriano Teixeira",
  email: "adriano@email.com",
  linkedin: "https://linkedin.com/in/adriano",
  resumo_profissional: "Backend Java.",
  experiencias: [
    {
      empresa: "Neoway",
      cargo: "Dev",
      periodo: "2020-2024",
      descricao: "APIs",
      contexto: "",
      responsabilidades: [],
      conquistas: [],
      skills: [],
    },
  ],
  formacoes: [{ instituicao: "UFSC", curso: "Computação", periodo: "2015" }],
  certificacoes: [{ nome: "AWS SAA", instituicao: "AWS", ano: "2023" }],
  idiomas: [{ idioma: "Inglês", nivel: "AVANCADO", nivel_cefr: null }],
  titulo_profissional: "",
  contato: { telefone: "", cidade: "", uf: "" },
  tecnologias: ["Java", "AWS"],
};

describe("perfilParaFormulario", () => {
  it("devolve um formulário vazio quando não há perfil", () => {
    const formulario = perfilParaFormulario(null);

    expect(formulario.nome_completo).toBe("");
    expect(formulario.experiencias).toEqual([]);
    expect(formulario.tecnologias).toEqual([]);
  });

  it("copia os dados do perfil e as tecnologias, na mesma ordem", () => {
    const formulario = perfilParaFormulario(perfil);

    expect(formulario.nome_completo).toBe("Adriano Teixeira");
    expect(formulario.experiencias).toEqual([
      {
        empresa: "Neoway",
        cargo: "Dev",
        periodo: "2020-2024",
        descricao: "APIs",
        contexto: "",
        responsabilidades: "",
        conquistas: [],
        skills: [],
        origem_das_skills: {},
        tipo: "EMPREGO",
        produtos: [],
      },
    ]);
    expect(formulario.idiomas).toEqual([{ idioma: "Inglês", nivel: "AVANCADO", nivel_cefr: "" }]);
    expect(formulario.tecnologias).toEqual(["Java", "AWS"]);
  });
});

describe("formularioParaEntrada", () => {
  it("monta a entrada da API com o identificador, textos aparados e tecnologias sem itens vazios", () => {
    const formulario: FormularioPerfil = {
      ...perfilParaFormulario(perfil),
      nome_completo: "  Adriano Teixeira ",
      experiencias: [
        {
          empresa: " Neoway ",
          cargo: "Dev ",
          periodo: "2020",
          descricao: " APIs ",
          contexto: "",
          responsabilidades: "",
          conquistas: [],
          skills: [],
          origem_das_skills: {},
          tipo: "EMPREGO" as const,
          produtos: [] as string[],
        },
      ],
      tecnologias: [" Java", "AWS ", "", "Kafka"],
    };

    const entrada = formularioParaEntrada(formulario, "adriano");

    expect(entrada.perfil_identificador).toBe("adriano");
    expect(entrada.nome_completo).toBe("Adriano Teixeira");
    expect(entrada.experiencias).toEqual([
      {
        empresa: "Neoway",
        cargo: "Dev",
        periodo: "2020",
        descricao: "APIs",
        contexto: "",
        responsabilidades: [],
        conquistas: [],
        skills: [],
        tipo: "EMPREGO",
        produtos: [],
      },
    ]);
    expect(entrada.tecnologias).toEqual(["Java", "AWS", "Kafka"]);
  });

  it("faz o caminho de ida e volta sem perder dados", () => {
    const entrada = formularioParaEntrada(perfilParaFormulario(perfil), "adriano");

    const esperado = {
      ...perfil,
      experiencias: perfil.experiencias!.map((e) => ({ ...e, tipo: "EMPREGO", produtos: [] })),
      gravar_elucidacoes_no_perfil: true,
    };

    expect(entrada).toEqual(esperado);
  });

  it("mantém a configuração de gravar a edição guiada por ATS desligada", () => {
    const desligado: PerfilEstruturado = { ...perfil, gravar_elucidacoes_no_perfil: false };

    const entrada = formularioParaEntrada(perfilParaFormulario(desligado), "adriano");

    expect(entrada.gravar_elucidacoes_no_perfil).toBe(false);
  });
});

describe("conquistas da experiência", () => {
  const conquistas = [
    { texto: "Reduzi o tempo de deploy.", origem: "MANUAL" as const },
    { texto: "Atuei com o cliente em um MVP.", origem: "RESPOSTA_PERGUNTA" as const },
  ];

  it("perfil salvo antes do banco de conquistas abre com a lista vazia", () => {
    const antigo: PerfilEstruturado = {
      ...perfil,
      experiencias: [{ empresa: "Neoway", cargo: "Dev", periodo: "2020", descricao: "APIs" }],
    };

    const formulario = perfilParaFormulario(antigo);

    expect(formulario.experiencias[0]?.conquistas).toEqual([]);
  });

  it("copia as conquistas com a origem para o formulário", () => {
    const comConquistas: PerfilEstruturado = {
      ...perfil,
      experiencias: [{ ...perfil.experiencias![0]!, conquistas }],
    };

    const formulario = perfilParaFormulario(comConquistas);

    expect(formulario.experiencias[0]?.conquistas).toEqual(conquistas);
  });

  it("na entrada apara o texto, mantém a origem e descarta conquistas em branco", () => {
    const formulario: FormularioPerfil = {
      ...perfilParaFormulario(perfil),
      experiencias: [
        {
          empresa: "Neoway",
          cargo: "Dev",
          periodo: "2020",
          descricao: "APIs",
          contexto: "",
          responsabilidades: "",
          skills: [],
          origem_das_skills: {},
          tipo: "EMPREGO" as const,
          produtos: [] as string[],
          conquistas: [
            { texto: "  Reduzi o tempo de deploy.  ", origem: "MANUAL" },
            { texto: "   ", origem: "MANUAL" },
            { texto: "Atuei com o cliente em um MVP.", origem: "RESPOSTA_PERGUNTA" },
          ],
        },
      ],
    };

    const entrada = formularioParaEntrada(formulario, "adriano");

    expect(entrada.experiencias?.[0]?.conquistas).toEqual(conquistas);
  });
});

const BLOCOS = {
  empresa: "Starian",
  cargo: "Dev",
  periodo: "2024 - Atual",
  descricao: "",
  contexto: "  ERP financeiro.  ",
  responsabilidades: "Projetar telas\n\n  Testar entregas  \n",
  conquistas: [{ texto: "Atendi 1.000 usuários.", origem: "MANUAL" as const }],
  skills: ["Java", "SQL"],
  origem_das_skills: {},
  tipo: "EMPREGO" as const,
  produtos: [] as string[],
};

describe("quatro blocos da experiência", () => {
  it("perfil com blocos abre com as responsabilidades em linhas e as skills em tags", () => {
    const comBlocos: PerfilEstruturado = {
      ...perfil,
      experiencias: [
        {
          empresa: "Starian",
          cargo: "Dev",
          periodo: "2024",
          descricao: "",
          contexto: "ERP.",
          responsabilidades: ["Projetar telas", "Testar entregas"],
          conquistas: [],
          skills: [
            { nome: "Java", origem: "INFORMADA" },
            { nome: "SQL", origem: "ADICIONADA_ATS" },
          ],
        },
      ],
    };

    const experiencia = perfilParaFormulario(comBlocos).experiencias[0]!;

    expect(experiencia.contexto).toBe("ERP.");
    expect(experiencia.responsabilidades).toBe("Projetar telas\nTestar entregas");
    expect(experiencia.skills).toEqual(["Java", "SQL"]);
    expect(experiencia.origem_das_skills).toEqual({ java: "INFORMADA", sql: "ADICIONADA_ATS" });
  });

  it("na entrada apara o contexto e separa as responsabilidades em lista sem linhas em branco", () => {
    const formulario: FormularioPerfil = {
      ...perfilParaFormulario(perfil),
      experiencias: [BLOCOS],
    };

    const experiencia = formularioParaEntrada(formulario, "adriano").experiencias![0]!;

    expect(experiencia.contexto).toBe("ERP financeiro.");
    expect(experiencia.responsabilidades).toEqual(["Projetar telas", "Testar entregas"]);
    expect(experiencia.skills).toEqual([
      { nome: "Java", origem: "INFORMADA" },
      { nome: "SQL", origem: "INFORMADA" },
    ]);
  });

  it("temBlocos e ehLegada distinguem o perfil antigo do estruturado", () => {
    expect(temBlocos(BLOCOS)).toBe(true);
    expect(ehLegada(BLOCOS)).toBe(false);
    const antiga = {
      ...BLOCOS,
      descricao: "APIs.",
      contexto: "",
      responsabilidades: "",
      conquistas: [],
      skills: [],
      origem_das_skills: {},
      tipo: "EMPREGO" as const,
      produtos: [] as string[],
    };
    expect(temBlocos(antiga)).toBe(false);
    expect(ehLegada(antiga)).toBe(true);
    expect(ehLegada({ ...antiga, descricao: "  " })).toBe(false);
  });

  it("experienciaParaIA leva a descrição e os quatro blocos limpos", () => {
    expect(experienciaParaIA(BLOCOS)).toEqual({
      empresa: "Starian",
      cargo: "Dev",
      periodo: "2024 - Atual",
      descricao: "",
      contexto: "ERP financeiro.",
      responsabilidades: ["Projetar telas", "Testar entregas"],
      conquistas: ["Atendi 1.000 usuários."],
      skills: ["Java", "SQL"],
    });
  });

  it("textoDosBlocos junta os blocos um item por linha, como o backend", () => {
    expect(textoDosBlocos(BLOCOS)).toBe(
      "Projetar telas\nTestar entregas\nAtendi 1.000 usuários.\nERP financeiro.\nJava, SQL",
    );
  });
});

describe("qualidade do currículo no perfil (JOB-0053)", () => {
  it("preserva a origem das skills e marca como informada a skill nova", () => {
    const comOrigens: PerfilEstruturado = {
      ...perfil,
      experiencias: [
        {
          empresa: "Starian",
          cargo: "Dev",
          periodo: "2024",
          descricao: "",
          skills: [{ nome: "Java", origem: "ADICIONADA_ATS" }],
        },
      ],
    };
    const formulario = perfilParaFormulario(comOrigens);
    formulario.experiencias[0]!.skills.push("SQL");

    const skills = formularioParaEntrada(formulario, "adriano").experiencias![0]!.skills;

    expect(skills).toEqual([
      { nome: "Java", origem: "ADICIONADA_ATS" },
      { nome: "SQL", origem: "INFORMADA" },
    ]);
  });

  it("leva título, contato e nível CEFR do perfil ao formulário e de volta à entrada", () => {
    const completo: PerfilEstruturado = {
      ...perfil,
      titulo_profissional: "Engenheiro de Software",
      contato: { telefone: "11 99999-0000", cidade: "São Paulo", uf: "sp" },
      idiomas: [{ idioma: "Inglês", nivel: "AVANCADO", nivel_cefr: "C1" }],
    };

    const formulario = perfilParaFormulario(completo);
    const entrada = formularioParaEntrada(formulario, "adriano");

    expect(formulario.titulo_profissional).toBe("Engenheiro de Software");
    expect(entrada.contato).toEqual({ telefone: "11 99999-0000", cidade: "São Paulo", uf: "SP" });
    expect(entrada.idiomas).toEqual([{ idioma: "Inglês", nivel: "AVANCADO", nivel_cefr: "C1" }]);
  });

  it("não converte o nível do idioma em CEFR sozinho", () => {
    const entrada = formularioParaEntrada(perfilParaFormulario(perfil), "adriano");

    expect(entrada.idiomas?.[0]?.nivel_cefr).toBeNull();
  });
});
