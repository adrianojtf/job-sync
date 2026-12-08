import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { PerguntaDeCompletude } from "../../api/tipos";
import { CompletarPerfil } from "./CompletarPerfil";

const produtos: PerguntaDeCompletude = {
  tipo: "PRODUTOS",
  texto: "Quais produtos ou sistemas você atendeu como Dev na Acme?",
  experiencia_indice: 0,
  tecnologia: null,
};

const versao: PerguntaDeCompletude = {
  tipo: "VERSAO_DA_TECNOLOGIA",
  texto: "Qual versão de Java você usou na Acme?",
  experiencia_indice: 0,
  tecnologia: "Java",
};

function renderizar(props: Partial<Parameters<typeof CompletarPerfil>[0]> = {}) {
  const aoGravar = vi.fn();
  render(<CompletarPerfil perguntas={[produtos, versao]} aoGravar={aoGravar} {...props} />);
  return { aoGravar };
}

describe("CompletarPerfil", () => {
  it("não aparece sem perguntas", () => {
    const { container } = render(<CompletarPerfil perguntas={[]} aoGravar={vi.fn()} />);

    expect(container).toBeEmptyDOMElement();
  });

  it("mostra uma caixa de resposta para cada pergunta", () => {
    renderizar();

    expect(screen.getByRole("textbox", { name: produtos.texto })).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: versao.texto })).toBeInTheDocument();
  });

  it("só habilita a gravação depois de uma resposta", async () => {
    renderizar();
    const gravar = screen.getByRole("button", { name: "Gravar no perfil" });
    expect(gravar).toBeDisabled();

    await userEvent.type(screen.getByRole("textbox", { name: versao.texto }), "17");

    expect(gravar).toBeEnabled();
  });

  it("envia só as perguntas respondidas, com o texto aparado", async () => {
    const { aoGravar } = renderizar();
    await userEvent.type(screen.getByRole("textbox", { name: versao.texto }), "  17 ");

    await userEvent.click(screen.getByRole("button", { name: "Gravar no perfil" }));

    expect(aoGravar).toHaveBeenCalledWith([{ pergunta: versao, resposta: "17" }]);
  });

  it("não grava nada sem o clique de confirmação", async () => {
    const { aoGravar } = renderizar();

    await userEvent.type(screen.getByRole("textbox", { name: produtos.texto }), "Portal");

    expect(aoGravar).not.toHaveBeenCalled();
  });

  it("explica que a resposta só entra no currículo depois de gravada e confirmada", () => {
    renderizar();

    expect(screen.getByText(/só entram no perfil depois que você gravar/i)).toBeInTheDocument();
  });

  it("mostra o resultado da gravação", () => {
    renderizar({ mensagem: "Gravado no perfil." });

    expect(screen.getByRole("status")).toHaveTextContent("Gravado no perfil.");
  });
});
