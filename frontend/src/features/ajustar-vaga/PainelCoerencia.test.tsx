import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { AvaliacaoCoerencia, AvaliacaoSecaoCoerencia } from "../../api/tipos";
import type { ChaveDaSecao } from "./coerencia-por-secao";
import { PainelCoerencia } from "./PainelCoerencia";

const secao = (sobrescritas: Partial<AvaliacaoSecaoCoerencia> = {}): AvaliacaoSecaoCoerencia => ({
  tipo: "resumo",
  rotulo: "Resumo",
  score: 85,
  sinalizada: false,
  dimensoes: {},
  acoes_sugeridas: [],
  ...sobrescritas,
});

const avaliacao = (secoes: AvaliacaoSecaoCoerencia[], scoreGeral = 72): AvaliacaoCoerencia => ({
  score_geral: scoreGeral,
  secoes,
});

const propsBase = {
  avaliacao: null as AvaliacaoCoerencia | null,
  scoreAnterior: null as number | null,
  carregando: false,
  erro: null as "indisponivel" | "falha" | null,
  secoesDesatualizadas: new Set<ChaveDaSecao>(),
  aoAvaliar: vi.fn(),
  aoIrParaSecao: vi.fn(),
};

describe("PainelCoerencia", () => {
  it("antes da primeira avaliação, oferece o botão Avaliar e explica o que ela mede", () => {
    render(<PainelCoerencia {...propsBase} />);

    const painel = screen.getByRole("region", { name: /coerência do currículo/i });
    expect(within(painel).getByRole("button", { name: "Avaliar" })).toBeEnabled();
    expect(painel).toHaveTextContent(/sem verificação factual externa/i);
  });

  it("pede a avaliação ao clicar em Avaliar", async () => {
    const aoAvaliar = vi.fn();
    render(<PainelCoerencia {...propsBase} aoAvaliar={aoAvaliar} />);

    await userEvent.click(screen.getByRole("button", { name: "Avaliar" }));

    expect(aoAvaliar).toHaveBeenCalledTimes(1);
  });

  it("depois da avaliação, mostra o score geral e troca o botão por Reavaliar", () => {
    render(<PainelCoerencia {...propsBase} avaliacao={avaliacao([secao()], 72)} />);

    const painel = screen.getByRole("region", { name: /coerência do currículo/i });
    expect(painel).toHaveTextContent("72");
    expect(within(painel).getByRole("button", { name: "Reavaliar" })).toBeInTheDocument();
  });

  it("mostra a variação em relação à avaliação anterior", () => {
    render(
      <PainelCoerencia {...propsBase} avaliacao={avaliacao([secao()], 72)} scoreAnterior={65} />,
    );

    expect(screen.getByText(/antes: 65/i)).toBeInTheDocument();
    expect(screen.getByText("+7")).toBeInTheDocument();
  });

  it("indica quando o score não mudou", () => {
    render(
      <PainelCoerencia {...propsBase} avaliacao={avaliacao([secao()], 72)} scoreAnterior={72} />,
    );

    expect(screen.getByText(/sem variação/i)).toBeInTheDocument();
  });

  it("lista cada seção com o rótulo, o score e o nível em texto", () => {
    render(
      <PainelCoerencia
        {...propsBase}
        avaliacao={avaliacao([
          secao({ rotulo: "Resumo", score: 90 }),
          secao({ tipo: "competencias", rotulo: "Competências", score: 70 }),
          secao({
            tipo: "rascunho_inteiro",
            rotulo: "Rascunho inteiro",
            score: 40,
            sinalizada: true,
          }),
        ])}
      />,
    );

    const itens = screen.getAllByRole("listitem");
    expect(itens[0]).toHaveTextContent("Resumo");
    expect(itens[0]).toHaveTextContent("90");
    expect(itens[0]).toHaveTextContent("Alta");
    expect(itens[1]).toHaveTextContent("Média");
    expect(itens[2]).toHaveTextContent("Baixa");
  });

  it("nas seções sinalizadas, mostra o aviso textual e as ações sugeridas", () => {
    render(
      <PainelCoerencia
        {...propsBase}
        avaliacao={avaliacao([
          secao({ score: 40, sinalizada: true, acoes_sugeridas: ["Confira o perfil."] }),
          secao({ tipo: "competencias", rotulo: "Competências", score: 90 }),
        ])}
      />,
    );

    const [sinalizada, normal] = screen.getAllByRole("listitem");
    expect(sinalizada).toHaveTextContent(/revisar/i);
    expect(sinalizada).toHaveTextContent("Confira o perfil.");
    expect(normal).not.toHaveTextContent(/revisar/i);
  });

  it("clicar no rótulo de uma seção leva ao campo dela, pela chave da seção", async () => {
    const aoIrParaSecao = vi.fn();
    render(
      <PainelCoerencia
        {...propsBase}
        aoIrParaSecao={aoIrParaSecao}
        avaliacao={avaliacao([
          secao(),
          secao({ tipo: "experiencia", rotulo: "Experiência: Dev na Acme" }),
          secao({ tipo: "experiencia", rotulo: "Experiência: QA na Beta" }),
          secao({ tipo: "rascunho_inteiro", rotulo: "Rascunho inteiro" }),
        ])}
      />,
    );

    await userEvent.click(screen.getByRole("button", { name: /experiência: qa na beta/i }));

    expect(aoIrParaSecao).toHaveBeenCalledWith("experiencia:1");
    expect(screen.queryByRole("button", { name: /rascunho inteiro/i })).not.toBeInTheDocument();
  });

  it("marca como desatualizadas só as seções editadas e avisa que a avaliação está desatualizada", () => {
    render(
      <PainelCoerencia
        {...propsBase}
        secoesDesatualizadas={new Set<ChaveDaSecao>(["resumo", "rascunho_inteiro"])}
        avaliacao={avaliacao([
          secao(),
          secao({ tipo: "competencias", rotulo: "Competências" }),
          secao({ tipo: "rascunho_inteiro", rotulo: "Rascunho inteiro" }),
        ])}
      />,
    );

    const [resumo, competencias, inteiro] = screen.getAllByRole("listitem");
    expect(resumo).toHaveTextContent(/desatualizada/i);
    expect(competencias).not.toHaveTextContent(/desatualizada/i);
    expect(inteiro).toHaveTextContent(/desatualizada/i);
    expect(screen.getByText(/avaliação desatualizada/i)).toBeInTheDocument();
  });

  it("sem edições, não mostra o aviso de desatualizada", () => {
    render(<PainelCoerencia {...propsBase} avaliacao={avaliacao([secao()])} />);

    expect(screen.queryByText(/desatualizada/i)).not.toBeInTheDocument();
  });

  it("avisa que está avaliando e não deixa pedir de novo", () => {
    render(<PainelCoerencia {...propsBase} avaliacao={avaliacao([secao()])} carregando />);

    expect(screen.getByText(/avaliando/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reavaliar" })).toHaveAttribute("aria-busy", "true");
  });

  it("explica o erro de provedor indisponível e mantém o último resultado", () => {
    render(
      <PainelCoerencia {...propsBase} erro="indisponivel" avaliacao={avaliacao([secao()], 72)} />,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(/serviço de avaliação.*indisponível/i);
    expect(screen.getByRole("region", { name: /coerência do currículo/i })).toHaveTextContent("72");
  });

  it("explica a falha genérica e diz que dá para continuar editando", () => {
    render(<PainelCoerencia {...propsBase} erro="falha" />);

    expect(screen.getByRole("alert")).toHaveTextContent(/não foi possível avaliar/i);
    expect(screen.getByRole("alert")).toHaveTextContent(/continuar editando/i);
  });

  it("o resultado fica numa região com atualização educada para leitores de tela", () => {
    render(<PainelCoerencia {...propsBase} avaliacao={avaliacao([secao()], 72)} />);

    expect(screen.getByText("72").closest("[aria-live]")).toHaveAttribute("aria-live", "polite");
  });
});
