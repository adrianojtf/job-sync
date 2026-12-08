import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { PendenciaDoCurriculo } from "../../api/tipos";
import { PontosParaConferir } from "./PontosParaConferir";

const critica: PendenciaDoCurriculo = {
  codigo: "OBRIGATORIO_SEM_EVIDENCIA",
  severidade: "CRITICA",
  secao: "Vaga",
  mensagem: "A vaga exige Kafka e o seu perfil não traz evidência.",
  acao: "Se você tem essa experiência, inclua-a no perfil.",
};

const atencao: PendenciaDoCurriculo = {
  codigo: "METRICA_FRACA",
  severidade: "ATENCAO",
  secao: "Experiências",
  mensagem: "Em Dev (TechCorp), 1 conquista(s) sem número ou resultado.",
  acao: "Acrescente o resultado, se você o conhece.",
};

describe("PontosParaConferir", () => {
  it("não aparece sem pontos nem pendências", () => {
    const { container } = render(<PontosParaConferir quantidade={0} />);

    expect(container).toBeEmptyDOMElement();
  });

  it("soma as pendências aos demais pontos no resumo", () => {
    render(<PontosParaConferir quantidade={1} pendencias={[critica, atencao]} />);

    expect(screen.getByText(/3 pontos para conferir antes de gerar o PDF/)).toBeInTheDocument();
  });

  it("diz a severidade em texto e mostra a mensagem e a ação de cada pendência", () => {
    render(<PontosParaConferir quantidade={0} pendencias={[critica, atencao]} />);

    const itens = screen.getAllByRole("listitem");

    expect(itens[0]).toHaveTextContent("Crítica");
    expect(itens[0]).toHaveTextContent(critica.mensagem);
    expect(itens[0]).toHaveTextContent(critica.acao);
    expect(itens[1]).toHaveTextContent("Atenção");
  });

  it("oferece ir para as experiências nas pendências dessa seção", async () => {
    const usuario = userEvent.setup();
    const aoIrParaSecao = vi.fn();
    render(
      <PontosParaConferir
        quantidade={0}
        pendencias={[critica, atencao]}
        aoIrParaSecao={aoIrParaSecao}
      />,
    );

    expect(screen.getAllByRole("button", { name: /ir para as experiências/i })).toHaveLength(1);
    await usuario.click(screen.getByRole("button", { name: /ir para as experiências/i }));

    expect(aoIrParaSecao).toHaveBeenCalledWith("Experiências");
  });
});
