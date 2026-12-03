import { useCallback, useEffect, useRef, useState } from "react";
import { useApiClient } from "../../api/api-client-context";
import { ApiError } from "../../api/api-error";
import type { AvaliacaoCoerencia, ContextoVaga, RascunhoCurriculoAdaptado } from "../../api/tipos";
import type { ChaveDaSecao } from "./coerencia-por-secao";

interface Parametros {
  /** Falso quando o rascunho não vem do perfil estruturado: não há base de comparação. */
  habilitado: boolean;
  perfil: string;
  /** Lê o rascunho atual do formulário no momento do pedido, com as edições ainda não salvas. */
  obterRascunho: () => RascunhoCurriculoAdaptado;
  contextoVaga: ContextoVaga;
}

/** `indisponivel`: o provedor está fora do ar ou sem chave (502). `falha`: qualquer outro problema. */
export type ErroDaCoerencia = "indisponivel" | "falha";

const STATUS_PROVEDOR_INDISPONIVEL = 502;

interface EstadoCoerencia {
  avaliacao: AvaliacaoCoerencia | null;
  /** Score geral da avaliação anterior, para mostrar a variação; nulo antes da segunda avaliação. */
  scoreAnterior: number | null;
  carregando: boolean;
  erro: ErroDaCoerencia | null;
  secoesDesatualizadas: ReadonlySet<ChaveDaSecao>;
}

const ESTADO_INICIAL: EstadoCoerencia = {
  avaliacao: null,
  scoreAnterior: null,
  carregando: false,
  erro: null,
  secoesDesatualizadas: new Set(),
};

function classificarErro(erro: unknown): ErroDaCoerencia {
  return erro instanceof ApiError && erro.status === STATUS_PROVEDOR_INDISPONIVEL
    ? "indisponivel"
    : "falha";
}

/**
 * Avaliação de coerência do rascunho em edição (JOB-0052). Só avalia quando o usuário pede: a avaliação
 * chama a IA e demora, e o resultado é um aviso que nunca bloqueia nada. Mantém uma requisição em voo,
 * e um pedido feito nesse intervalo é ignorado. Editar uma seção, avisado por `registrarEdicao`, marca
 * o resultado dela e o do rascunho inteiro como desatualizados até a próxima avaliação.
 */
export function useCoerenciaDoRascunho({
  habilitado,
  perfil,
  obterRascunho,
  contextoVaga,
}: Parametros) {
  const api = useApiClient();
  const [estado, setEstado] = useState<EstadoCoerencia>(ESTADO_INICIAL);
  const emVoo = useRef(false);
  const montado = useRef(true);
  const avaliacaoAtual = useRef<AvaliacaoCoerencia | null>(null);
  // Seções editadas desde a avaliação que está na tela: é o que a deixa desatualizada.
  const editadasDesdeAAvaliacao = useRef(new Set<ChaveDaSecao>());
  // Seções editadas depois que o pedido em voo leu o rascunho: o resultado dele já nasce defasado nelas.
  const editadasComOPedidoEmVoo = useRef(new Set<ChaveDaSecao>());
  const atual = useRef({ perfil, obterRascunho, contextoVaga });
  // Atualizado depois de cada renderização, antes de qualquer pedido do usuário.
  useEffect(() => {
    atual.current = { perfil, obterRascunho, contextoVaga };
  });

  useEffect(() => {
    montado.current = true;
    return () => {
      montado.current = false;
    };
  }, []);

  const executar = useCallback(async () => {
    if (!habilitado || emVoo.current) return;
    emVoo.current = true;
    const { perfil: perfilAtual, obterRascunho: ler, contextoVaga: vaga } = atual.current;
    editadasComOPedidoEmVoo.current = new Set();
    setEstado((anterior) => ({ ...anterior, carregando: true, erro: null }));
    try {
      const resposta = await api.avaliarCoerencia({
        perfil_identificador: perfilAtual,
        descricao_vaga: vaga.descricao_vaga,
        idioma_alvo: vaga.idioma_alvo,
        curriculo_em_edicao: ler(),
      });
      if (!montado.current) return;
      const anterior = avaliacaoAtual.current;
      avaliacaoAtual.current = resposta;
      editadasDesdeAAvaliacao.current = new Set(editadasComOPedidoEmVoo.current);
      setEstado({
        avaliacao: resposta,
        scoreAnterior: anterior?.score_geral ?? null,
        carregando: false,
        erro: null,
        secoesDesatualizadas: new Set(editadasDesdeAAvaliacao.current),
      });
    } catch (erro) {
      if (!montado.current) return;
      setEstado((anterior) => ({ ...anterior, carregando: false, erro: classificarErro(erro) }));
    } finally {
      emVoo.current = false;
    }
  }, [api, habilitado]);

  const avaliar = useCallback(() => {
    void executar();
  }, [executar]);

  const registrarEdicao = useCallback((secao: ChaveDaSecao) => {
    for (const editada of [secao, "rascunho_inteiro"] as const) {
      editadasDesdeAAvaliacao.current.add(editada);
      editadasComOPedidoEmVoo.current.add(editada);
    }
    setEstado((anterior) => ({
      ...anterior,
      secoesDesatualizadas: new Set(editadasDesdeAAvaliacao.current),
    }));
  }, []);

  return {
    ...estado,
    desatualizada: estado.avaliacao !== null && estado.secoesDesatualizadas.size > 0,
    avaliar,
    registrarEdicao,
  };
}
