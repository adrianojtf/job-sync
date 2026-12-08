/** Confirmação das tecnologias gerais, sem experiência marcada. */
export const CONFIRMACAO_GERAL = -1;

/** A adição de uma lacuna real só segue com a confirmação de cada experiência marcada (RF15). */
export function confirmacoesCompletas(marcadas: number[], confirmadas: number[]): boolean {
  const exigidas = marcadas.length > 0 ? marcadas : [CONFIRMACAO_GERAL];
  return exigidas.every((indice) => confirmadas.includes(indice));
}
