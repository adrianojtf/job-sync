import { render, screen } from "@testing-library/react";
import { AVALIACAO_VAGA, dimensao } from "../../test/fixtures";
import { AvaliacaoVagaResultado } from "./AvaliacaoVagaResultado";

const INFORMACOES = {
  senioridade: { informada: true, certeza: 0.93 },
  modalidade: { informada: false, certeza: 0.12 },
  tipo_de_contrato: { informada: true, certeza: 0.8 },
};

describe("AvaliacaoVagaResultado", () => {
  it("mostra o score e as quatro dimensões originais", () => {
    render(<AvaliacaoVagaResultado avaliacao={AVALIACAO_VAGA} />);

    expect(screen.getByText("78")).toBeInTheDocument();
    for (const nome of ["Completude", "Clareza", "Relevância", "Inclusão"]) {
      expect(screen.getByRole("meter", { name: nome })).toBeInTheDocument();
    }
    expect(
      screen.queryByRole("meter", { name: "Exigências proporcionais" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Informações do anúncio")).not.toBeInTheDocument();
  });

  it("acrescenta os sinais de alerta quando a avaliação os traz", () => {
    render(
      <AvaliacaoVagaResultado
        avaliacao={{
          ...AVALIACAO_VAGA,
          exigencias_proporcionais: dimensao(25, "exigentes"),
          descricao_especifica: dimensao(100, "muito específica"),
        }}
      />,
    );

    expect(screen.getByRole("meter", { name: "Exigências proporcionais" })).toHaveAttribute(
      "aria-valuenow",
      "25",
    );
    expect(screen.getByRole("meter", { name: "Descrição específica" })).toHaveAttribute(
      "aria-valuenow",
      "100",
    );
  });

  it("mostra o que o anúncio informa sobre senioridade, modalidade e contrato", () => {
    render(<AvaliacaoVagaResultado avaliacao={{ ...AVALIACAO_VAGA, informacoes: INFORMACOES }} />);

    expect(screen.getByRole("heading", { name: "Informações do anúncio" })).toBeInTheDocument();
    expect(screen.getByText("Senioridade: informada")).toBeInTheDocument();
    expect(screen.getByText("Modalidade: não informada")).toBeInTheDocument();
    expect(screen.getByText("Tipo de contrato: informado")).toBeInTheDocument();
  });

  it("não fala de salário nem de benefícios", () => {
    render(<AvaliacaoVagaResultado avaliacao={{ ...AVALIACAO_VAGA, informacoes: INFORMACOES }} />);

    expect(screen.queryByText(/salário|benefícios/i)).not.toBeInTheDocument();
  });
});
