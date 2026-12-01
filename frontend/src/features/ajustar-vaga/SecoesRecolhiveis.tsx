import { useId, useState } from "react";
import { useWatch, type UseFormReturn } from "react-hook-form";
import { Field } from "../../shared/ui/Field";
import { Panel } from "../../shared/ui/Panel";
import type { FormularioRevisao } from "./formulario-revisao";
import estilos from "./SecoesRecolhiveis.module.css";

export interface SecaoRecolhivel {
  /** Posição da seção em `secoes` do formulário. */
  indice: number;
  /** Título da linha, ex.: "Formação acadêmica". */
  titulo: string;
  /** Rótulo do campo de texto, ex.: "Formação". */
  rotulo: string;
}

interface Props {
  form: UseFormReturn<FormularioRevisao>;
  secoes: SecaoRecolhivel[];
}

const primeiraLinha = (texto: string) =>
  texto
    .split("\n")
    .map((linha) => linha.trim())
    .find(Boolean) ?? "";

/**
 * Formação, certificações e idiomas da revisão em um único painel, com uma linha recolhida por
 * seção e a primeira linha do texto como resumo. O campo fica sempre montado, só escondido, para o
 * texto editado entrar no rascunho mesmo com a linha fechada.
 */
export function SecoesRecolhiveis({ form, secoes }: Props) {
  const [abertas, setAbertas] = useState<Set<number>>(new Set());
  const idBase = useId();
  const valores = useWatch({ control: form.control, name: "secoes" });
  if (secoes.length === 0) return null;

  const alternar = (indice: number) =>
    setAbertas((atuais) => {
      const proximas = new Set(atuais);
      if (!proximas.delete(indice)) proximas.add(indice);
      return proximas;
    });

  return (
    <Panel titulo="Formação, certificações e idiomas">
      <div className={estilos.linhas}>
        {secoes.map((secao) => {
          const aberta = abertas.has(secao.indice);
          const idCorpo = `${idBase}-${secao.indice}`;
          return (
            <div key={secao.indice} className={estilos.linha}>
              <button
                type="button"
                className={estilos.cabeca}
                aria-expanded={aberta}
                aria-controls={idCorpo}
                onClick={() => alternar(secao.indice)}
              >
                <strong>{secao.titulo}</strong>
                <span className={estilos.resumo}>
                  {primeiraLinha(valores?.[secao.indice]?.conteudo ?? "")}
                </span>
                <span className={estilos.chevron} aria-hidden="true">
                  ▾
                </span>
              </button>
              <div id={idCorpo} className={estilos.corpo} hidden={!aberta}>
                <Field
                  tipoCampo="textarea"
                  rotulo={secao.rotulo}
                  {...form.register(`secoes.${secao.indice}.conteudo`)}
                />
              </div>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}
