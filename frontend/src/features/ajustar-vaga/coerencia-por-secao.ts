import type { AvaliacaoSecaoCoerencia } from "../../api/tipos";

/** Identifica uma seção do rascunho: as experiências são numeradas pela ordem em que aparecem. */
export type ChaveDaSecao = "resumo" | "competencias" | "rascunho_inteiro" | `experiencia:${number}`;

/** Uma chave por seção avaliada, na mesma ordem da resposta da API. */
export function chavesDasSecoes(secoes: readonly AvaliacaoSecaoCoerencia[]): ChaveDaSecao[] {
  let proximaExperiencia = 0;
  return secoes.map(
    (secao): ChaveDaSecao =>
      secao.tipo === "experiencia" ? `experiencia:${proximaExperiencia++}` : secao.tipo,
  );
}
