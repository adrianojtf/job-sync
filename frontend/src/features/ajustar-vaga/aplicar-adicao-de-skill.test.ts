import type { FormularioRevisao } from "./formulario-revisao";
import { aplicarAdicaoDeSkill } from "./aplicar-adicao-de-skill";

const formulario = (): FormularioRevisao => ({
  nome_completo: "Ana Souza",
  email: "",
  linkedin: "",
  titulo: "",
  resumo_profissional: "Engenheira backend.",
  experiencias: [
    {
      empresa: "Acme",
      cargo: "Dev",
      periodo: "2022 - Atual",
      contexto: "",
      responsabilidades: "Manter APIs de pagamento.\nRevisar código.",
      conquistas: "",
      skills: ["Java"],
    },
    {
      empresa: "Beta",
      cargo: "QA",
      periodo: "2020 - 2022",
      contexto: "",
      responsabilidades: "Automatizar testes.",
      conquistas: "",
      skills: [],
    },
  ],
  competencias: [{ nome: "Linguagens", tags: ["Java"] }],
  secoes: [],
});

describe("aplicarAdicaoDeSkill", () => {
  it("a skill entra nas experiências marcadas e nas competências, sem tocar nas outras", () => {
    const resultado = aplicarAdicaoDeSkill(formulario(), "Redis", [0], []);

    expect(resultado.experiencias.get(0)?.skills).toEqual(["Java", "Redis"]);
    expect(resultado.experiencias.has(1)).toBe(false);
    expect(resultado.competencias).toEqual([
      { nome: "Linguagens", tags: ["Java"] },
      { nome: "Tecnologias", tags: ["Redis"] },
    ]);
  });

  it("várias experiências marcadas recebem a skill e as competências só uma vez", () => {
    const resultado = aplicarAdicaoDeSkill(formulario(), "Redis", [0, 1], []);

    expect(resultado.experiencias.get(0)?.skills).toEqual(["Java", "Redis"]);
    expect(resultado.experiencias.get(1)?.skills).toEqual(["Redis"]);
    expect(resultado.competencias?.filter((c) => c.tags.includes("Redis"))).toHaveLength(1);
  });

  it("sem experiência marcada a skill entra só nas competências", () => {
    const resultado = aplicarAdicaoDeSkill(formulario(), "Redis", [], []);

    expect(resultado.experiencias.size).toBe(0);
    expect(resultado.competencias).toEqual([
      { nome: "Linguagens", tags: ["Java"] },
      { nome: "Tecnologias", tags: ["Redis"] },
    ]);
  });

  it("troca a responsabilidade aceita mantendo a posição das outras", () => {
    const resultado = aplicarAdicaoDeSkill(
      formulario(),
      "Redis",
      [0],
      [
        {
          indiceExperiencia: 0,
          original: "Manter APIs de pagamento.",
          nova: "Manter APIs de pagamento usando Redis.",
        },
      ],
    );

    expect(resultado.experiencias.get(0)?.responsabilidades).toBe(
      "Manter APIs de pagamento usando Redis.\nRevisar código.",
    );
    expect(resultado.substituicoesNaoEncontradas).toEqual([]);
  });

  it("localiza o original sem diferenciar caixa, acento ou pontuação", () => {
    const resultado = aplicarAdicaoDeSkill(
      formulario(),
      "Redis",
      [0],
      [{ indiceExperiencia: 0, original: "revisar codigo", nova: "Revisar código com Redis." }],
    );

    expect(resultado.experiencias.get(0)?.responsabilidades).toBe(
      "Manter APIs de pagamento.\nRevisar código com Redis.",
    );
  });

  it("original que já não está no formulário é ignorado e informado, mas a skill entra", () => {
    const substituicao = {
      indiceExperiencia: 0,
      original: "Texto que mudou.",
      nova: "Texto que mudou com Redis.",
    };

    const resultado = aplicarAdicaoDeSkill(formulario(), "Redis", [0], [substituicao]);

    expect(resultado.substituicoesNaoEncontradas).toEqual([substituicao]);
    expect(resultado.experiencias.get(0)?.skills).toEqual(["Java", "Redis"]);
    expect(resultado.experiencias.get(0)?.responsabilidades).toBe(
      "Manter APIs de pagamento.\nRevisar código.",
    );
  });

  it("skill já presente em tudo não altera nada", () => {
    const resultado = aplicarAdicaoDeSkill(formulario(), "java", [0], []);

    expect(resultado.experiencias.size).toBe(0);
    expect(resultado.competencias).toBeUndefined();
  });

  it("substituição para experiência que não existe é informada", () => {
    const substituicao = { indiceExperiencia: 7, original: "a", nova: "b" };

    const resultado = aplicarAdicaoDeSkill(formulario(), "Redis", [], [substituicao]);

    expect(resultado.substituicoesNaoEncontradas).toEqual([substituicao]);
  });
});
