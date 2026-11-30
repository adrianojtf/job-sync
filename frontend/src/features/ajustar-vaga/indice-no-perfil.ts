interface Identificacao {
  cargo: string;
  empresa: string;
}

const chave = (valor: string) => valor.trim().toLowerCase();

/**
 * Posição da experiência no perfil, achada pelo cargo e pela empresa: a ordem das experiências do
 * currículo em edição pode diferir da do perfil. Devolve -1 quando não há uma igual.
 */
export function indiceNoPerfil(
  experienciasDoPerfil: Identificacao[],
  experiencia: Identificacao | undefined,
): number {
  if (!experiencia) return -1;
  return experienciasDoPerfil.findIndex(
    (candidata) =>
      chave(candidata.cargo) === chave(experiencia.cargo) &&
      chave(candidata.empresa) === chave(experiencia.empresa),
  );
}
