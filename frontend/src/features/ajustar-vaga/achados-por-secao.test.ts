import type { AchadoAts } from "../../api/tipos";
import { achadosDoResumo, achadosDaExperiencia, achadosDasTecnologias } from "./achados-por-secao";

const achado = (
  requisito: string,
  destino: AchadoAts["destino"],
  indice: number | null,
): AchadoAts => ({
  requisito,
  lacuna_real: false,
  destino,
  tipo_evidencia: "USO",
  indice_experiencia: indice,
});

const achados = [
  achado("Kafka", "RESPONSABILIDADE", 0),
  achado("Redis", "SKILL", 1),
  achado("Liderança", "CONTEXTO", null),
  achado("Docker", "SKILL", null),
];

describe("achados por seção", () => {
  it("a experiência recebe os achados apontados para ela", () => {
    expect(achadosDaExperiencia(achados, 0).map((a) => a.requisito)).toEqual(["Kafka"]);
    expect(achadosDaExperiencia(achados, 1).map((a) => a.requisito)).toEqual(["Redis"]);
    expect(achadosDaExperiencia(achados, 2)).toEqual([]);
  });

  it("o resumo recebe os achados sem experiência que não são skill", () => {
    expect(achadosDoResumo(achados).map((a) => a.requisito)).toEqual(["Liderança"]);
  });

  it("as tecnologias recebem as skills, com ou sem experiência apontada", () => {
    expect(achadosDasTecnologias(achados).map((a) => a.requisito)).toEqual(["Redis", "Docker"]);
  });
});
