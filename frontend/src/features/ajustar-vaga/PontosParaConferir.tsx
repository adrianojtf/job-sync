import { useId, type ReactNode } from "react";
import estilos from "./PontosParaConferir.module.css";

interface Props {
  /** Quantos pontos o bloco reúne; com zero, ele não aparece. */
  quantidade: number;
  children: ReactNode;
}

/** Os avisos da revisão reunidos em um bloco recolhido, para não empurrar a edição para baixo. */
export function PontosParaConferir({ quantidade, children }: Props) {
  const idConteudo = useId();
  if (quantidade === 0) return null;
  return (
    <details className={estilos.bloco}>
      <summary className={estilos.resumo} aria-controls={idConteudo}>
        <span aria-hidden="true">⚠</span>
        {quantidade} {quantidade === 1 ? "ponto" : "pontos"} para conferir antes de gerar o PDF
        <span className={estilos.seta} aria-hidden="true">
          ▾
        </span>
      </summary>
      <div id={idConteudo} className={estilos.conteudo}>
        {children}
      </div>
    </details>
  );
}
