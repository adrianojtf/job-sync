import type { ReactNode } from "react";
import estilos from "./BarraDeAcoes.module.css";

interface Props {
  /** Rótulo da região, lido por leitores de tela. */
  rotulo: string;
  /** O que a barra diz sobre o estado atual (ex.: "Sem alterações"). */
  estado: ReactNode;
  /** Destaca o estado com o ponto âmbar (há algo pendente). */
  pendente?: boolean;
  /** Os botões da barra. */
  children: ReactNode;
}

/** Barra de ações fixa no fim da tela: estado à esquerda e botões à direita. */
export function BarraDeAcoes({ rotulo, estado, pendente = false, children }: Props) {
  return (
    <div
      role="group"
      aria-label={rotulo}
      className={[estilos.barra, pendente && estilos.pendente].filter(Boolean).join(" ")}
    >
      <span className={estilos.estado}>
        <span className={estilos.ponto} aria-hidden="true" />
        {estado}
      </span>
      {children}
    </div>
  );
}
