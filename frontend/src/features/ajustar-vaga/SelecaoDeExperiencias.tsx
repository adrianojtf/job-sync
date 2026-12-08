import { useId } from "react";
import { Aviso } from "../../shared/ui/Aviso";
import { CONFIRMACAO_GERAL } from "./confirmacoes-da-selecao";
import estilos from "./SelecaoDeExperiencias.module.css";

interface Props {
  /** O que o candidato diz ter usado ou feito, nas frases de apoio: "Redis" ou "documentação técnica". */
  assunto: string;
  /** Verbo da confirmação: "usei" para uma skill, "fiz" para uma responsabilidade. */
  verbo: string;
  experiencias: { cargo: string; empresa: string }[];
  marcadas: number[];
  aoAlternar: (indice: number) => void;
  /** Lacuna real: o ATS não achou evidência no currículo, então o candidato confirma antes de adicionar. */
  lacunaReal: boolean;
  /** Índices das experiências cuja confirmação foi dada; `CONFIRMACAO_GERAL` vale quando nenhuma está marcada. */
  confirmadas: number[];
  aoConfirmar: (indice: number, confirmou: boolean) => void;
}

/** Escolha das experiências e a confirmação de veracidade das adições rápidas do ATS (JOB-0050). */
export function SelecaoDeExperiencias({
  assunto,
  verbo,
  experiencias,
  marcadas,
  aoAlternar,
  lacunaReal,
  confirmadas,
  aoConfirmar,
}: Props) {
  const idLegenda = useId();
  return (
    <>
      {lacunaReal && (
        <Aviso tom="alerta">
          O ATS não encontrou nada sobre {assunto} no seu currículo. Confirme que você {verbo} antes
          de adicionar.
        </Aviso>
      )}
      <fieldset className={estilos.grupo}>
        <legend id={idLegenda} className={estilos.legenda}>
          Experiências em que você {verbo} {assunto}
        </legend>
        <ul aria-labelledby={idLegenda} className={estilos.lista}>
          {experiencias.map((experiencia, indice) => (
            <li key={indice}>
              <label className={estilos.linha}>
                <input
                  type="checkbox"
                  className={estilos.caixa}
                  checked={marcadas.includes(indice)}
                  onChange={() => aoAlternar(indice)}
                />
                <span
                  className={estilos.nome}
                >{`${experiencia.cargo} - ${experiencia.empresa}`}</span>
              </label>
              {lacunaReal && marcadas.includes(indice) && (
                <Confirmacao
                  texto={`Confirmo que ${verbo} ${assunto} em ${experiencia.cargo} - ${experiencia.empresa}`}
                  confirmada={confirmadas.includes(indice)}
                  aoAlterar={(confirmou) => aoConfirmar(indice, confirmou)}
                />
              )}
            </li>
          ))}
        </ul>
      </fieldset>
      {lacunaReal && marcadas.length === 0 && (
        <Confirmacao
          texto={`Confirmo que ${verbo} ${assunto}`}
          confirmada={confirmadas.includes(CONFIRMACAO_GERAL)}
          aoAlterar={(confirmou) => aoConfirmar(CONFIRMACAO_GERAL, confirmou)}
        />
      )}
    </>
  );
}

function Confirmacao({
  texto,
  confirmada,
  aoAlterar,
}: {
  texto: string;
  confirmada: boolean;
  aoAlterar: (confirmou: boolean) => void;
}) {
  return (
    <label className={estilos.confirmacao}>
      <input
        type="checkbox"
        className={estilos.caixa}
        checked={confirmada}
        onChange={(evento) => aoAlterar(evento.target.checked)}
      />
      <span>{texto}</span>
    </label>
  );
}
