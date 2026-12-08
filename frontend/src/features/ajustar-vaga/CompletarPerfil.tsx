import { useId, useState } from "react";
import type { PerguntaDeCompletude } from "../../api/tipos";
import { Button } from "../../shared/ui/Button";
import estilos from "./CompletarPerfil.module.css";

export interface RespostaAoPerfil {
  pergunta: PerguntaDeCompletude;
  resposta: string;
}

/** A pergunta se identifica pelo conteúdo, não pela posição: a lista encolhe depois de cada gravação. */
const chaveDe = (pergunta: PerguntaDeCompletude) =>
  `${pergunta.tipo}|${String(pergunta.experiencia_indice)}|${pergunta.tecnologia ?? ""}`;

interface Props {
  perguntas: PerguntaDeCompletude[];
  /** Chamado só no clique de "Gravar no perfil", com as perguntas que o usuário respondeu. */
  aoGravar: (respostas: RespostaAoPerfil[]) => void;
  gravando?: boolean;
  /** Resultado da última gravação, lido por leitores de tela. */
  mensagem?: string;
}

/**
 * Perguntas que completam o perfil (JOB-0053): produtos, framework do cargo atual e versão. O sistema
 * só pergunta; nada é sugerido nem preenchido, e a resposta só entra no perfil quando o usuário grava.
 */
export function CompletarPerfil({ perguntas, aoGravar, gravando = false, mensagem }: Props) {
  const prefixo = useId();
  const [respostas, setRespostas] = useState<Record<string, string>>({});
  if (perguntas.length === 0 && !mensagem) return null;

  const respondidas = perguntas.flatMap((pergunta) => {
    const resposta = (respostas[chaveDe(pergunta)] ?? "").trim();
    return resposta ? [{ pergunta, resposta }] : [];
  });

  return (
    <div className={estilos.bloco}>
      <p className={estilos.titulo}>Complete o seu perfil</p>
      <p>
        Responda só o que for verdade. As respostas só entram no perfil depois que você gravar, e o
        sistema não preenche nada por você.
      </p>
      {perguntas.map((pergunta) => {
        const chave = chaveDe(pergunta);
        const id = `${prefixo}-${chave}`;
        return (
          <div key={chave} className={estilos.pergunta}>
            <label htmlFor={id}>{pergunta.texto}</label>
            <input
              id={id}
              type="text"
              value={respostas[chave] ?? ""}
              onChange={(evento) => setRespostas({ ...respostas, [chave]: evento.target.value })}
            />
          </div>
        );
      })}
      <Button
        variante="secondary"
        disabled={respondidas.length === 0 || gravando}
        onClick={() => aoGravar(respondidas)}
      >
        Gravar no perfil
      </Button>
      <p role="status" className={estilos.mensagem}>
        {mensagem}
      </p>
    </div>
  );
}
