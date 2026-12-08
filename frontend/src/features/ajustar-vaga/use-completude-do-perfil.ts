import { useCallback, useEffect, useState } from "react";
import { useApiClient } from "../../api/api-client-context";
import type { AnaliseVaga, PerguntaDeCompletude } from "../../api/tipos";
import type { RespostaAoPerfil } from "./CompletarPerfil";

interface Parametros {
  /** Falso quando não há perfil de origem: sem perfil, não há o que perguntar. */
  habilitado: boolean;
  perfil: string;
  analiseVaga: AnaliseVaga;
}

/**
 * Perguntas de completude do perfil (JOB-0053). Buscam-se uma vez, ao abrir a revisão; se falharem,
 * a revisão segue sem elas. Só gravam depois do clique do usuário, e a pergunta gravada sai da lista.
 */
export function useCompletudeDoPerfil({ habilitado, perfil, analiseVaga }: Parametros) {
  const api = useApiClient();
  const [perguntas, setPerguntas] = useState<PerguntaDeCompletude[]>([]);
  const [gravando, setGravando] = useState(false);
  const [mensagem, setMensagem] = useState("");

  useEffect(() => {
    if (!habilitado) return;
    let ativo = true;
    api
      .gerarPerguntasDeCompletude({ perfil_identificador: perfil, analise_vaga: analiseVaga })
      .then((resposta) => {
        if (ativo) setPerguntas(resposta);
      })
      .catch(() => undefined);
    return () => {
      ativo = false;
    };
    // As perguntas valem para a vaga e o perfil da abertura da revisão; edições não as refazem.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api, habilitado, perfil]);

  const gravar = useCallback(
    async (respondidas: RespostaAoPerfil[]) => {
      setGravando(true);
      setMensagem("");
      try {
        const perfilGravado = await api.aplicarCompletudeNoPerfil(
          perfil,
          respondidas.map(({ pergunta, resposta }) => ({
            tipo: pergunta.tipo,
            experiencia_indice: pergunta.experiencia_indice,
            resposta,
            tecnologia: pergunta.tecnologia,
          })),
        );
        if (perfilGravado.gravar_elucidacoes_no_perfil === false) {
          setMensagem("Seu perfil está com a gravação das respostas desligada. Nada foi gravado.");
          return;
        }
        const gravadas = new Set(respondidas.map(({ pergunta }) => pergunta));
        setPerguntas((atuais) => atuais.filter((pergunta) => !gravadas.has(pergunta)));
        setMensagem("Gravado no perfil. A resposta entra no currículo na próxima adaptação.");
      } catch {
        setMensagem("Não foi possível gravar no perfil. Tente de novo.");
      } finally {
        setGravando(false);
      }
    },
    [api, perfil],
  );

  return { perguntas, gravando, mensagem, gravar };
}
