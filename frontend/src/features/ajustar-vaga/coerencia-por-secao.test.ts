import type { AvaliacaoSecaoCoerencia } from "../../api/tipos";
import { chaveDoCampoEditado, chavesDasSecoes } from "./coerencia-por-secao";

const secao = (tipo: AvaliacaoSecaoCoerencia["tipo"], rotulo: string): AvaliacaoSecaoCoerencia => ({
  tipo,
  rotulo,
  score: 80,
  sinalizada: false,
  dimensoes: {},
  acoes_sugeridas: [],
});

describe("chavesDasSecoes", () => {
  it("dá uma chave por seção, numerando as experiências pela ordem em que aparecem", () => {
    const secoes = [
      secao("resumo", "Resumo"),
      secao("experiencia", "Experiência: Dev na Acme"),
      secao("experiencia", "Experiência: Analista na Beta"),
      secao("competencias", "Competências"),
      secao("rascunho_inteiro", "Rascunho inteiro"),
    ];

    expect(chavesDasSecoes(secoes)).toEqual([
      "resumo",
      "experiencia:0",
      "experiencia:1",
      "competencias",
      "rascunho_inteiro",
    ]);
  });

  it("não numera quem não é experiência", () => {
    expect(chavesDasSecoes([secao("competencias", "Competências")])).toEqual(["competencias"]);
  });

  it("devolve lista vazia sem seções", () => {
    expect(chavesDasSecoes([])).toEqual([]);
  });
});

describe("chaveDoCampoEditado", () => {
  it.each([
    ["resumo_profissional", "resumo"],
    ["competencias", "competencias"],
    ["competencias.0.tags", "competencias"],
    ["experiencias.2.cargo", "experiencia:2"],
    ["experiencias.0.conquistas.1", "experiencia:0"],
    ["secoes.1.conteudo", "rascunho_inteiro"],
    ["nome_completo", "rascunho_inteiro"],
    [undefined, "rascunho_inteiro"],
  ])("o campo %s pertence à seção %s", (campo, chave) => {
    expect(chaveDoCampoEditado(campo)).toBe(chave);
  });
});
