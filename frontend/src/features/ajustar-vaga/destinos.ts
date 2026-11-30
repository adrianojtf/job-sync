import type { AchadoAts } from "../../api/tipos";

export type Destino = AchadoAts["destino"];

/** Onde o conteúdo novo entra na experiência, no texto que o candidato lê (JOB-0049). */
export const ROTULO_DESTINO: Record<Destino, string> = {
  CONQUISTA: "Conquista",
  RESPONSABILIDADE: "Responsabilidade",
  CONTEXTO: "Contexto",
  SKILL: "Skill",
};
