/** Dados da edição guiada por ATS (JOB-0049) que a tela de revisão não tem sozinha. */
export interface GuiaAts {
  /** Perfil que recebe o conteúdo aprovado, quando `gravarNoPerfil` está ligado. */
  perfilIdentificador: string;
  gravarNoPerfil: boolean;
  /** Experiências do perfil: a posição de cada uma no perfil pode diferir da posição no currículo. */
  experienciasDoPerfil: { cargo: string; empresa: string }[];
}
