import type { AvaliacaoSecaoCoerencia } from "../../api/tipos";

/** Identifica uma seção do rascunho: as experiências são numeradas pela ordem em que aparecem. */
export type ChaveDaSecao = "resumo" | "competencias" | "rascunho_inteiro" | `experiencia:${number}`;

/** Uma chave por seção avaliada, na mesma ordem da resposta da API. */
export function chavesDasSecoes(secoes: readonly AvaliacaoSecaoCoerencia[]): ChaveDaSecao[] {
  return secoesComChave(secoes).map(({ chave }) => chave);
}

/** Cada seção avaliada junto da sua chave, para quem precisa dos dois ao percorrer a resposta. */
export function secoesComChave(
  secoes: readonly AvaliacaoSecaoCoerencia[],
): { secao: AvaliacaoSecaoCoerencia; chave: ChaveDaSecao }[] {
  let proximaExperiencia = 0;
  return secoes.map((secao) => ({
    secao,
    chave: secao.tipo === "experiencia" ? `experiencia:${proximaExperiencia++}` : secao.tipo,
  }));
}

/**
 * Seção do rascunho a que pertence um campo do formulário de revisão. Dados pessoais e seções de
 * texto livre não têm avaliação própria: só deixam desatualizado o rascunho inteiro.
 */
export function chaveDoCampoEditado(nome: string | undefined): ChaveDaSecao {
  if (nome === "resumo_profissional") return "resumo";
  if (nome?.startsWith("competencias")) return "competencias";
  const experiencia = /^experiencias\.(\d+)/.exec(nome ?? "");
  return experiencia ? `experiencia:${Number(experiencia[1])}` : "rascunho_inteiro";
}
