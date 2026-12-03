import type { AvaliacaoSecaoCoerencia } from "../../api/tipos";
import { chavesDasSecoes } from "./coerencia-por-secao";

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
