import { useCallback, useEffect, useRef, useState } from "react";
import { useApiClient } from "../../api/api-client-context";
import type { AnaliseAts, ContextoVaga, RascunhoCurriculoAdaptado } from "../../api/tipos";

/** Espera depois do último pedido antes de reavaliar, para não chamar a IA a cada edição (JOB-0049). */
export const ATRASO_EM_MS = 800;

/** O endpoint de análise exige um identificador de currículo; o rascunho em edição não tem um. */
const CURRICULO_EM_EDICAO = "em-edicao";

interface Parametros {
  habilitado: boolean;
  /** Lê o rascunho atual do formulário no momento da análise, não o de quando o pedido foi feito. */
  obterRascunho: () => RascunhoCurriculoAdaptado;
  contextoVaga: ContextoVaga;
}

interface EstadoAts {
  analise: AnaliseAts | null;
  /** Nota da análise anterior, para mostrar a variação; nulo antes da segunda análise. */
  notaAnterior: number | null;
  carregando: boolean;
  erro: boolean;
}

const ESTADO_INICIAL: EstadoAts = {
  analise: null,
  notaAnterior: null,
  carregando: false,
  erro: false,
};

/**
 * ATS do currículo adaptado em edição (JOB-0049): analisa o rascunho ao abrir e reavalia por pedido.
 * Mantém uma requisição em voo; um pedido feito nesse intervalo refaz a análise com o texto mais
 * novo quando ela termina.
 */
export function useAtsDoRascunho({ habilitado, obterRascunho, contextoVaga }: Parametros) {
  const api = useApiClient();
  const [estado, setEstado] = useState<EstadoAts>(ESTADO_INICIAL);
  const temporizador = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const emVoo = useRef(false);
  const pendente = useRef(false);
  const montado = useRef(true);
  const ultimoEnviado = useRef<string | null>(null);
  const analiseAtual = useRef<AnaliseAts | null>(null);
  const atual = useRef({ obterRascunho, contextoVaga });
  // Atualizado depois de cada renderização, antes de qualquer análise agendada ou pedida pelo usuário.
  useEffect(() => {
    atual.current = { obterRascunho, contextoVaga };
  });

  const executar = useCallback(async () => {
    if (emVoo.current) {
      pendente.current = true;
      return;
    }
    emVoo.current = true;
    // Um pedido feito durante a análise refaz tudo com o texto mais novo, sem requisições simultâneas.
    do {
      pendente.current = false;
      const { obterRascunho: ler, contextoVaga: vaga } = atual.current;
      const rascunho = ler();
      ultimoEnviado.current = JSON.stringify(rascunho);
      setEstado((anterior) => ({ ...anterior, carregando: true, erro: false }));
      try {
        const resposta = await api.analisarAts(CURRICULO_EM_EDICAO, {
          descricao_vaga: vaga.descricao_vaga,
          idioma_alvo: vaga.idioma_alvo,
          curriculo_em_edicao: rascunho,
        });
        if (!montado.current) break;
        const anterior = analiseAtual.current;
        analiseAtual.current = resposta;
        setEstado({
          analise: resposta,
          notaAnterior: anterior?.nota ?? null,
          carregando: pendente.current,
          erro: false,
        });
      } catch {
        if (!montado.current) break;
        setEstado((anterior) => ({ ...anterior, carregando: pendente.current, erro: true }));
      }
    } while (pendente.current);
    emVoo.current = false;
  }, [api]);

  useEffect(() => {
    montado.current = true;
    if (!habilitado) return undefined;
    // Agendado e cancelável: no StrictMode só a montagem definitiva dispara a análise.
    const abertura = setTimeout(() => void executar(), 0);
    return () => {
      clearTimeout(abertura);
      clearTimeout(temporizador.current);
      montado.current = false;
    };
  }, [habilitado, executar]);

  const reavaliar = useCallback(() => {
    if (!habilitado) return;
    clearTimeout(temporizador.current);
    temporizador.current = setTimeout(() => void executar(), ATRASO_EM_MS);
  }, [habilitado, executar]);

  const aoSairDoCampo = useCallback(() => {
    if (!habilitado) return;
    if (JSON.stringify(atual.current.obterRascunho()) !== ultimoEnviado.current) reavaliar();
  }, [habilitado, reavaliar]);

  return { ...estado, reavaliar, aoSairDoCampo };
}
