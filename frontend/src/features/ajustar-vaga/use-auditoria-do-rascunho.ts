import { useCallback, useEffect, useRef, useState } from "react";
import { useApiClient } from "../../api/api-client-context";
import type { AnaliseVaga, PendenciaDoCurriculo, RascunhoCurriculoAdaptado } from "../../api/tipos";

/** Pausa na edição antes de reauditar: a auditoria é local, mas não precisa rodar a cada tecla. */
export const ATRASO_DA_AUDITORIA_MS = 800;

interface Parametros {
  /** Falso quando não há perfil de origem: sem base de evidência, as pendências ficam como vieram. */
  habilitado: boolean;
  perfil: string;
  analiseVaga: AnaliseVaga;
  /** As pendências que a adaptação devolveu; valem até a primeira auditoria. */
  pendenciasIniciais: PendenciaDoCurriculo[];
  /** Lê o rascunho atual do formulário no momento da auditoria, com as edições ainda não salvas. */
  obterRascunho: () => RascunhoCurriculoAdaptado;
}

/**
 * Pendências do rascunho em edição (JOB-0053). Cada edição agenda uma auditoria depois de uma pausa;
 * edições seguidas viram uma só. A auditoria é um conselho: se falhar, a lista anterior fica na tela,
 * e o servidor ainda confere as críticas ao gerar o PDF.
 */
export function useAuditoriaDoRascunho({
  habilitado,
  perfil,
  analiseVaga,
  pendenciasIniciais,
  obterRascunho,
}: Parametros) {
  const api = useApiClient();
  const [pendencias, setPendencias] = useState(pendenciasIniciais);
  const temporizador = useRef<ReturnType<typeof setTimeout>>(undefined);
  const montado = useRef(true);
  const atual = useRef({ perfil, analiseVaga, obterRascunho });
  // Atualizado depois de cada renderização, antes de qualquer auditoria agendada.
  useEffect(() => {
    atual.current = { perfil, analiseVaga, obterRascunho };
  });

  useEffect(() => {
    montado.current = true;
    return () => {
      montado.current = false;
      clearTimeout(temporizador.current);
    };
  }, []);

  const auditar = useCallback(async () => {
    const { perfil: perfilAtual, analiseVaga: analise, obterRascunho: ler } = atual.current;
    try {
      const resposta = await api.auditarCurriculo({
        perfil_identificador: perfilAtual,
        analise_vaga: analise,
        curriculo_em_edicao: ler(),
      });
      if (montado.current) setPendencias(resposta.pendencias);
    } catch {
      // Mantém a lista anterior: a auditoria nunca bloqueia a edição.
    }
  }, [api]);

  const registrarEdicao = useCallback(() => {
    if (!habilitado) return;
    clearTimeout(temporizador.current);
    temporizador.current = setTimeout(() => void auditar(), ATRASO_DA_AUDITORIA_MS);
  }, [auditar, habilitado]);

  return { pendencias, registrarEdicao };
}
