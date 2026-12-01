import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { AnaliseAts } from "../../api/tipos";
import { PainelAts } from "./PainelAts";

const analise = (sobrescritas: Partial<AnaliseAts> = {}): AnaliseAts => ({
  nome_completo: "Ana Souza",
  nota: 71,
  requisitos_faltantes: [],
  sugestoes: [],
  achados: [],
  ...sobrescritas,
});

const propsBase = {
  notaAnterior: null,
  carregando: false,
  erro: false,
  rotulosDasExperiencias: ["Dev - Acme", "QA - Beta"],
  aoReavaliar: vi.fn(),
};

describe("PainelAts", () => {
  it("mostra a nota da análise", () => {
    render(<PainelAts {...propsBase} analise={analise()} />);

    expect(screen.getByRole("region", { name: /aderência ao ats/i })).toHaveTextContent("71");
  });

  it("mostra a nota anterior e a variação quando a nota mudou", () => {
    render(<PainelAts {...propsBase} analise={analise({ nota: 71 })} notaAnterior={62} />);

    expect(screen.getByText(/antes: 62/i)).toBeInTheDocument();
    expect(screen.getByText("+9")).toBeInTheDocument();
  });

  it("indica quando a nota caiu", () => {
    render(<PainelAts {...propsBase} analise={analise({ nota: 60 })} notaAnterior={62} />);

    expect(screen.getByText("-2")).toBeInTheDocument();
  });

  it("indica quando a nota não mudou", () => {
    render(<PainelAts {...propsBase} analise={analise({ nota: 62 })} notaAnterior={62} />);

    expect(screen.getByText(/sem variação/i)).toBeInTheDocument();
  });

  it("sem nota, a análise é inconclusiva", () => {
    render(<PainelAts {...propsBase} analise={analise({ nota: null, inconclusiva: true })} />);

    expect(screen.getByText(/análise inconclusiva/i)).toBeInTheDocument();
  });

  it("avisa que está avaliando", () => {
    render(<PainelAts {...propsBase} analise={null} carregando />);

    expect(screen.getByText(/avaliando/i)).toBeInTheDocument();
  });

  it("avisa que a nota está desatualizada depois de alterações e some quando reavalia", () => {
    const { rerender } = render(<PainelAts {...propsBase} analise={analise()} desatualizada />);

    expect(screen.getByText(/depois desta avaliação/i)).toBeInTheDocument();

    rerender(<PainelAts {...propsBase} analise={analise()} desatualizada={false} />);

    expect(screen.queryByText(/depois desta avaliação/i)).not.toBeInTheDocument();
  });

  it("explica que a nota só muda quando o candidato manda reavaliar", () => {
    render(<PainelAts {...propsBase} analise={analise()} />);

    expect(screen.getByText(/use reavaliar para atualizar a nota/i)).toBeInTheDocument();
  });

  it("falha mostra o aviso e deixa reavaliar sem perder a edição", async () => {
    const aoReavaliar = vi.fn();
    render(<PainelAts {...propsBase} analise={null} erro aoReavaliar={aoReavaliar} />);

    expect(screen.getByRole("alert")).toHaveTextContent(/continuar editando/i);
    await userEvent.click(screen.getByRole("button", { name: /reavaliar/i }));

    expect(aoReavaliar).toHaveBeenCalledTimes(1);
  });

  it("lista cada achado com situação, destino e experiência alvo", () => {
    render(
      <PainelAts
        {...propsBase}
        analise={analise({
          achados: [
            {
              requisito: "Kafka",
              lacuna_real: false,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: 1,
            },
            {
              requisito: "Redis",
              lacuna_real: true,
              destino: "SKILL",
              tipo_evidencia: "USO",
              indice_experiencia: null,
            },
          ],
        })}
      />,
    );

    const kafka = screen.getByRole("listitem", { name: /kafka/i });
    expect(within(kafka).getByText(/ajuste de redação/i)).toBeInTheDocument();
    expect(within(kafka).getByText(/responsabilidade/i)).toBeInTheDocument();
    expect(within(kafka).getByText(/QA - Beta/)).toBeInTheDocument();
    const redis = screen.getByRole("listitem", { name: /redis/i });
    expect(within(redis).getByText(/lacuna real/i)).toBeInTheDocument();
    expect(within(redis).getByText(/skill/i)).toBeInTheDocument();
  });

  it("sem achados informa que nada precisa de elucidação", () => {
    render(<PainelAts {...propsBase} analise={analise()} />);

    expect(screen.getByText(/nenhum ponto a elucidar/i)).toBeInTheDocument();
  });

  describe("botão + de adição rápida", () => {
    const achados: AnaliseAts["achados"] = [
      {
        requisito: "Redis",
        lacuna_real: true,
        destino: "SKILL",
        tipo_evidencia: "USO",
        indice_experiencia: null,
      },
      {
        requisito: "Code review",
        lacuna_real: false,
        destino: "RESPONSABILIDADE",
        tipo_evidencia: "USO",
        indice_experiencia: 0,
      },
    ];

    it("aparece nos pontos de skill e de responsabilidade, não nos de conquista e contexto", () => {
      const todos: AnaliseAts["achados"] = [
        ...(achados ?? []),
        {
          requisito: "Redução de custos",
          lacuna_real: false,
          destino: "CONQUISTA",
          tipo_evidencia: "RESULTADO",
          indice_experiencia: 0,
        },
        {
          requisito: "Setor de pagamentos",
          lacuna_real: false,
          destino: "CONTEXTO",
          tipo_evidencia: "USO",
          indice_experiencia: 0,
        },
      ];
      render(
        <PainelAts {...propsBase} analise={analise({ achados: todos })} aoAdicionar={vi.fn()} />,
      );

      expect(
        screen.getByRole("button", { name: "Adicionar Redis ao currículo" }),
      ).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: "Adicionar Code review ao currículo" }),
      ).toBeInTheDocument();
      expect(
        screen.queryByRole("button", { name: /adicionar redução de custos/i }),
      ).not.toBeInTheDocument();
      expect(
        screen.queryByRole("button", { name: /adicionar setor de pagamentos/i }),
      ).not.toBeInTheDocument();
    });

    it("avisa qual achado foi escolhido ao clicar", async () => {
      const aoAdicionar = vi.fn();
      render(<PainelAts {...propsBase} analise={analise({ achados })} aoAdicionar={aoAdicionar} />);

      await userEvent.click(screen.getByRole("button", { name: "Adicionar Redis ao currículo" }));

      expect(aoAdicionar).toHaveBeenCalledWith(achados?.[0]);
    });

    it("sem a função de adição o botão não aparece", () => {
      render(<PainelAts {...propsBase} analise={analise({ achados })} />);

      expect(screen.queryByRole("button", { name: /adicionar redis/i })).not.toBeInTheDocument();
    });
  });
});
