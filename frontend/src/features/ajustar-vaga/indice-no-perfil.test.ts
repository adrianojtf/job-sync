import { indiceNoPerfil } from "./indice-no-perfil";

const perfil = [
  { cargo: "Dev Java", empresa: "Neoway" },
  { cargo: "Engenheiro", empresa: "TechCorp" },
];

describe("indiceNoPerfil", () => {
  it("acha a experiência pelo cargo e pela empresa, sem diferenciar caixa e espaços", () => {
    expect(indiceNoPerfil(perfil, { cargo: " engenheiro ", empresa: "TECHCORP" })).toBe(1);
  });

  it("devolve -1 quando não há uma experiência igual", () => {
    expect(indiceNoPerfil(perfil, { cargo: "Engenheiro", empresa: "Outra" })).toBe(-1);
  });

  it("devolve -1 sem experiência", () => {
    expect(indiceNoPerfil(perfil, undefined)).toBe(-1);
  });
});
