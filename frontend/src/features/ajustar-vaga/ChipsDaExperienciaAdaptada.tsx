import { textoParaLinhas } from "../../shared/formulario-curriculo/linhas";
import estilos from "../perfil/ChipsDaExperiencia.module.css";
import { Contagem } from "../perfil/ChipsDaExperiencia";
import type { ExperienciaAdaptadaFormulario } from "../../shared/formulario-curriculo/campos-curriculo";

interface Props {
  experiencia: ExperienciaAdaptadaFormulario;
  /** Quantos pontos do ATS apontam para esta experiência e ainda não foram resolvidos. */
  pontosDoAts: number;
}

/** Chips do cartão recolhido de uma experiência da revisão: pontos do ATS e contagem dos blocos. */
export function ChipsDaExperienciaAdaptada({ experiencia, pontosDoAts }: Props) {
  const responsabilidades = textoParaLinhas(experiencia.responsabilidades).length;
  const realizacoes = textoParaLinhas(experiencia.conquistas).length;
  return (
    <>
      {pontosDoAts > 0 && (
        <span className={`${estilos.chip} ${estilos.alerta}`}>
          {pontosDoAts} {pontosDoAts === 1 ? "ponto" : "pontos"} do ATS
        </span>
      )}
      <Contagem
        n={responsabilidades}
        um="responsabilidade"
        varios="responsabilidades"
        vazio="sem responsabilidades"
      />
      <Contagem n={realizacoes} um="realização" varios="realizações" vazio="sem realizações" />
      <Contagem n={experiencia.skills.length} um="skill" varios="skills" vazio="sem skills" />
    </>
  );
}
