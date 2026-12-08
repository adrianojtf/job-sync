import type { FormularioRevisao } from "./formulario-revisao";
import { aplicarItens } from "./aplicar-elucidacao";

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
      contexto: "Time de pagamentos.",
      responsabilidades: "Manter APIs.",
      conquistas: "Reduzi custos em 20%.",
      skills: ["Java"],
    },
  ],
  competencias: [{ nome: "Linguagens", tags: ["Java"] }],
  secoes: [],
});

describe("aplicarItens", () => {
  it("acrescenta a responsabilidade em uma nova linha", () => {
    const resultado = aplicarItens(formulario(), 0, [
      { destino: "RESPONSABILIDADE", texto: "Usei Kafka em eventos." },
    ]);

    expect(resultado.experiencia?.responsabilidades).toBe("Manter APIs.\nUsei Kafka em eventos.");
  });

  it("não repete responsabilidade nem conquista que já existe, sem diferenciar a caixa", () => {
    const resultado = aplicarItens(formulario(), 0, [
      { destino: "RESPONSABILIDADE", texto: "manter apis." },
      { destino: "CONQUISTA", texto: "REDUZI CUSTOS EM 20%." },
    ]);

    expect(resultado).toEqual({});
  });

  it("acrescenta a conquista e substitui o contexto", () => {
    const resultado = aplicarItens(formulario(), 0, [
      { destino: "CONQUISTA", texto: "Cortei a latência em 30%." },
      { destino: "CONTEXTO", texto: "Plataforma de pagamentos B2B." },
    ]);

    expect(resultado.experiencia?.conquistas).toBe(
      "Reduzi custos em 20%.\nCortei a latência em 30%.",
    );
    expect(resultado.experiencia?.contexto).toBe("Plataforma de pagamentos B2B.");
  });

  it("a skill nova entra na experiência e nas competências, na categoria padrão", () => {
    const resultado = aplicarItens(formulario(), 0, [{ destino: "SKILL", texto: "Kafka" }]);

    expect(resultado.experiencia?.skills).toEqual(["Java", "Kafka"]);
    expect(resultado.competencias).toEqual([
      { nome: "Linguagens", tags: ["Java"] },
      { nome: "Tecnologias", tags: ["Kafka"] },
    ]);
  });

  it("skill já presente na experiência e nas competências não muda nada", () => {
    const resultado = aplicarItens(formulario(), 0, [{ destino: "SKILL", texto: "java" }]);

    expect(resultado).toEqual({});
  });

  it("skill já presente só nas competências entra apenas na experiência", () => {
    const base = formulario();
    base.experiencias[0]!.skills = [];

    const resultado = aplicarItens(base, 0, [{ destino: "SKILL", texto: "Java" }]);

    expect(resultado.experiencia?.skills).toEqual(["Java"]);
    expect(resultado.competencias).toBeUndefined();
  });

  it("no resumo, cada item vira uma frase ao fim do texto, qualquer que seja o destino", () => {
    const resultado = aplicarItens(formulario(), "resumo", [
      { destino: "RESPONSABILIDADE", texto: "Atuo com Kafka." },
      { destino: "SKILL", texto: "Experiência em eventos." },
    ]);

    expect(resultado.resumo_profissional).toBe(
      "Engenheira backend. Atuo com Kafka. Experiência em eventos.",
    );
    expect(resultado.experiencia).toBeUndefined();
  });

  it("no resumo não repete uma frase que já está lá", () => {
    const resultado = aplicarItens(formulario(), "resumo", [
      { destino: "CONTEXTO", texto: "Engenheira backend." },
    ]);

    expect(resultado).toEqual({});
  });

  it("experiência inexistente não altera nada", () => {
    const resultado = aplicarItens(formulario(), 5, [{ destino: "SKILL", texto: "Kafka" }]);

    expect(resultado).toEqual({});
  });

  it("ignora item de texto vazio", () => {
    const resultado = aplicarItens(formulario(), 0, [{ destino: "SKILL", texto: "   " }]);

    expect(resultado).toEqual({});
  });
});
