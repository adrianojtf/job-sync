import { useEffect, useRef } from "react";
import { useApiClient } from "../../api/api-client-context";
import { ATRASO_EM_MS, MINIMO_DE_CARACTERES } from "./use-idioma-da-vaga";

/**
 * Pede ao backend que analise a descrição da vaga enquanto a pessoa a revisa (JOB-0051), para a
 * adaptação e o ATS encontrarem a análise pronta. Espera a digitação parar, pede uma única vez por
 * descrição e ignora qualquer falha: a pré-análise é uma otimização e nunca bloqueia nem avisa nada.
 */
export function usePreAnaliseDaVaga(descricao: string): void {
  const api = useApiClient();
  const jaPedidas = useRef(new Set<string>());
  const texto = descricao.trim();
  const analisavel = texto.length >= MINIMO_DE_CARACTERES;

  useEffect(() => {
    if (!analisavel || jaPedidas.current.has(texto)) return;
    const temporizador = setTimeout(() => {
      jaPedidas.current.add(texto);
      api.preAnalisarVaga(texto).catch(() => {});
    }, ATRASO_EM_MS);
    return () => clearTimeout(temporizador);
  }, [texto, analisavel, api]);
}
