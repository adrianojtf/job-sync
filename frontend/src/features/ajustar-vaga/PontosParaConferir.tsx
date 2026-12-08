import { useId, type ReactNode } from "react";
import type { PendenciaDoCurriculo } from "../../api/tipos";
import estilos from "./PontosParaConferir.module.css";

interface Props {
  /** Quantos pontos além das pendências o bloco reúne; sem nenhum ponto nem pendência, ele não aparece. */
  quantidade: number;
  /** Pendências da auditoria (JOB-0053), as críticas primeiro. */
  pendencias?: PendenciaDoCurriculo[];
  /** Leva o foco à parte do currículo a que a pendência se refere. */
  aoIrParaSecao?: (secao: string) => void;
  children?: ReactNode;
}

const SEVERIDADE: Record<PendenciaDoCurriculo["severidade"], string> = {
  CRITICA: "Crítica",
  ATENCAO: "Atenção",
};

/** Só as pendências de uma seção que o editor sabe focar ganham o atalho. */
const ATALHOS: Record<string, string> = { Experiências: "Ir para as experiências" };

/** Os avisos da revisão reunidos em um bloco recolhido, para não empurrar a edição para baixo. */
export function PontosParaConferir({
  quantidade,
  pendencias = [],
  aoIrParaSecao,
  children,
}: Props) {
  const idConteudo = useId();
  const total = quantidade + pendencias.length;
  if (total === 0) return null;
  return (
    <details className={estilos.bloco}>
      <summary className={estilos.resumo} aria-controls={idConteudo}>
        <span aria-hidden="true">⚠</span>
        {total} {total === 1 ? "ponto" : "pontos"} para conferir antes de gerar o PDF
        <span className={estilos.seta} aria-hidden="true">
          ▾
        </span>
      </summary>
      <div id={idConteudo} className={estilos.conteudo}>
        {pendencias.length > 0 && (
          <ul className={estilos.pendencias}>
            {pendencias.map((pendencia, indice) => (
              <li key={`${pendencia.codigo}-${indice}`} className={estilos.pendencia}>
                <span>
                  <span className={estilos.severidade}>{SEVERIDADE[pendencia.severidade]}:</span>{" "}
                  {pendencia.mensagem}
                </span>
                <span>{pendencia.acao}</span>
                {aoIrParaSecao && ATALHOS[pendencia.secao] && (
                  <button
                    type="button"
                    className={estilos.acaoDireta}
                    onClick={() => aoIrParaSecao(pendencia.secao)}
                  >
                    {ATALHOS[pendencia.secao]}
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        {children}
      </div>
    </details>
  );
}
