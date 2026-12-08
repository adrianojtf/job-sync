import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { CONFIRMACAO_GERAL, confirmacoesCompletas } from "./confirmacoes-da-selecao";
import { SelecaoDeExperiencias } from "./SelecaoDeExperiencias";

const experiencias = [
  { cargo: "Tech Lead", empresa: "Kron" },
  { cargo: "Desenvolvedor", empresa: "Kron" },
];

function renderizar(props: Partial<Parameters<typeof SelecaoDeExperiencias>[0]> = {}) {
  const aoAlternar = vi.fn();
  const aoConfirmar = vi.fn();
  render(
    <SelecaoDeExperiencias
      assunto="Redis"
      verbo="usei"
      experiencias={experiencias}
      marcadas={[]}
      aoAlternar={aoAlternar}
      lacunaReal
      confirmadas={[]}
      aoConfirmar={aoConfirmar}
      {...props}
    />,
  );
  return { aoAlternar, aoConfirmar };
}

describe("SelecaoDeExperiencias", () => {
  it("pede uma confirmação para cada experiência marcada", () => {
    renderizar({ marcadas: [0, 1] });

    expect(
      screen.getByRole("checkbox", { name: "Confirmo que usei Redis em Tech Lead - Kron" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("checkbox", { name: "Confirmo que usei Redis em Desenvolvedor - Kron" }),
    ).toBeInTheDocument();
  });

  it("não pede confirmação de uma experiência que não está marcada", () => {
    renderizar({ marcadas: [1] });

    expect(screen.queryByRole("checkbox", { name: /em Tech Lead - Kron/ })).not.toBeInTheDocument();
  });

  it("confirmar uma experiência avisa só o índice dela", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({ marcadas: [0, 1] });

    await usuario.click(
      screen.getByRole("checkbox", { name: "Confirmo que usei Redis em Desenvolvedor - Kron" }),
    );

    expect(aoConfirmar).toHaveBeenCalledWith(1, true);
  });

  it("mostra a confirmação de cada experiência com o estado dela", () => {
    renderizar({ marcadas: [0, 1], confirmadas: [1] });

    expect(
      screen.getByRole("checkbox", { name: "Confirmo que usei Redis em Tech Lead - Kron" }),
    ).not.toBeChecked();
    expect(
      screen.getByRole("checkbox", { name: "Confirmo que usei Redis em Desenvolvedor - Kron" }),
    ).toBeChecked();
  });

  it("sem lacuna real não pede confirmação nenhuma", () => {
    renderizar({ marcadas: [0], lacunaReal: false });

    expect(screen.queryByRole("checkbox", { name: /confirmo que/i })).not.toBeInTheDocument();
  });

  it("sem experiência marcada, uma única confirmação vale para as tecnologias gerais", () => {
    renderizar({ marcadas: [] });

    expect(screen.getAllByRole("checkbox", { name: /confirmo que usei redis/i })).toHaveLength(1);
  });
});

describe("confirmacoesCompletas", () => {
  it("exige a confirmação de cada experiência marcada", () => {
    expect(confirmacoesCompletas([0, 1], [0])).toBe(false);
    expect(confirmacoesCompletas([0, 1], [1, 0])).toBe(true);
  });

  it("sem experiência marcada, exige a confirmação geral", () => {
    expect(confirmacoesCompletas([], [])).toBe(false);
    expect(confirmacoesCompletas([], [CONFIRMACAO_GERAL])).toBe(true);
  });

  it("ignora a confirmação de uma experiência que foi desmarcada", () => {
    expect(confirmacoesCompletas([1], [0, 1])).toBe(true);
  });
});
