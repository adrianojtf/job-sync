import type { AchadoAts } from "../../api/tipos";

/** Achados que o botão "Elucidar e melhorar" de uma experiência oferece: os apontados para ela. */
export const achadosDaExperiencia = (achados: AchadoAts[], indice: number): AchadoAts[] =>
  achados.filter((achado) => achado.indice_experiencia === indice);

/** Achados do resumo: os que o ATS não ligou a uma experiência e que não são tecnologia. */
export const achadosDoResumo = (achados: AchadoAts[]): AchadoAts[] =>
  achados.filter((achado) => achado.indice_experiencia == null && achado.destino !== "SKILL");

/** Achados das tecnologias: as skills ausentes, com ou sem experiência apontada. */
export const achadosDasTecnologias = (achados: AchadoAts[]): AchadoAts[] =>
  achados.filter((achado) => achado.destino === "SKILL");
