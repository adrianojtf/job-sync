import { useId, type ReactNode } from "react";
import estilos from "./Panel.module.css";

interface Props {
  titulo?: string;
  subtitulo?: string;
  acoes?: ReactNode;
  /** Cabeçalho e corpo com menos espaço, para telas densas (revisão, ajuste de vaga). */
  compacto?: boolean;
  children: ReactNode;
}

export function Panel({ titulo, subtitulo, acoes, compacto = false, children }: Props) {
  const idTitulo = useId();
  return (
    <section
      className={[estilos.painel, compacto && estilos.compacto].filter(Boolean).join(" ")}
      aria-labelledby={titulo ? idTitulo : undefined}
    >
      {titulo && (
        <header className={estilos.cabecalho}>
          <div>
            <h2 id={idTitulo} className={estilos.titulo}>
              {titulo}
            </h2>
            {subtitulo && <p className={estilos.subtitulo}>{subtitulo}</p>}
          </div>
          {acoes}
        </header>
      )}
      <div className={estilos.corpo}>{children}</div>
    </section>
  );
}
