import { Aviso } from "../../shared/ui/Aviso";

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
  confirmou: boolean;
  aoConfirmar: (confirmou: boolean) => void;
}

/** Escolha das experiências e a confirmação de veracidade das adições rápidas do ATS (JOB-0050). */
export function SelecaoDeExperiencias({
  assunto,
  verbo,
  experiencias,
  marcadas,
  aoAlternar,
  lacunaReal,
  confirmou,
  aoConfirmar,
}: Props) {
  return (
    <>
      {lacunaReal && (
        <Aviso tom="alerta">
          O ATS não encontrou nada sobre {assunto} no seu currículo. Confirme que você {verbo} antes
          de adicionar.
        </Aviso>
      )}
      <fieldset>
        <legend>
          Experiências em que você {verbo} {assunto}
        </legend>
        {experiencias.map((experiencia, indice) => (
          <label key={indice}>
            <input
              type="checkbox"
              checked={marcadas.includes(indice)}
              onChange={() => aoAlternar(indice)}
            />{" "}
            {`${experiencia.cargo} - ${experiencia.empresa}`}
          </label>
        ))}
      </fieldset>
      {lacunaReal && (
        <label>
          <input
            type="checkbox"
            checked={confirmou}
            onChange={(evento) => aoConfirmar(evento.target.checked)}
          />{" "}
          Confirmo que {verbo} {assunto} nas experiências selecionadas
        </label>
      )}
    </>
  );
}
