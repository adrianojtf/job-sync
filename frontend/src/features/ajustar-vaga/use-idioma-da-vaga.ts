import { useEffect, useRef, useState } from "react";
import { useApiClient } from "../../api/api-client-context";
import type { IdiomaDetectado } from "../../api/tipos";

/** Descrições mais curtas que isto não dão sinal suficiente para detectar o idioma. */
export const MINIMO_DE_CARACTERES = 200;
/** Pausa na digitação antes de consultar, para não chamar a API a cada tecla. */
export const ATRASO_EM_MS = 800;
const TAMANHO_DA_AMOSTRA = 1500;

/**
 * Detecta o idioma da descrição da vaga (JOB-0048). Avisa `aoDetectar` só quando o backend
 * detectou de fato; falhas e resultados no idioma padrão são ignorados. O mesmo texto não é
 * consultado duas vezes.
 */
export function useIdiomaDaVaga(
  descricao: string,
  aoDetectar: (idioma: IdiomaDetectado["idioma"]) => void,
): IdiomaDetectado | null {
  const api = useApiClient();
  const [resultados, setResultados] = useState<ReadonlyMap<string, IdiomaDetectado>>(new Map());
  const resultadosAtuais = useRef(resultados);
  const aoDetectarAtual = useRef(aoDetectar);
  useEffect(() => {
    resultadosAtuais.current = resultados;
    aoDetectarAtual.current = aoDetectar;
  });

  const amostra = descricao.trim().slice(0, TAMANHO_DA_AMOSTRA);
  const consultavel = amostra.length >= MINIMO_DE_CARACTERES;

  useEffect(() => {
    if (!consultavel) return;
    const emCache = resultadosAtuais.current.get(amostra);
    if (emCache) {
      if (emCache.detectado) aoDetectarAtual.current(emCache.idioma);
      return;
    }
    let cancelado = false;
    const temporizador = setTimeout(() => {
      api
        .detectarIdioma(amostra)
        .then((resultado) => {
          setResultados((anteriores) => new Map(anteriores).set(amostra, resultado));
          if (!cancelado && resultado.detectado) aoDetectarAtual.current(resultado.idioma);
        })
        .catch(() => {});
    }, ATRASO_EM_MS);
    return () => {
      cancelado = true;
      clearTimeout(temporizador);
    };
  }, [amostra, consultavel, api]);

  return consultavel ? (resultados.get(amostra) ?? null) : null;
}
