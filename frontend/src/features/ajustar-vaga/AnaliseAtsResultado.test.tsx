import { render, screen } from "@testing-library/react";
import { AnaliseAtsResultado } from "./AnaliseAtsResultado";

const FALTANTE = { nome: "Kafka", categoria: "TECNOLOGIA", tipo: "EXPLICITO" };

describe("AnaliseAtsResultado", () => {
  it("mostra a nota, os requisitos não encontrados e as sugestões", () => {
    render(
      <AnaliseAtsResultado
        analise={{ nota: 82, requisitos_faltantes: [FALTANTE], sugestoes: ["Cite Kafka."] }}
      />,
    );

    expect(screen.getByText("82")).toBeInTheDocument();
    expect(screen.getByText(/de 100/)).toBeInTheDocument();
    expect(screen.getByText("Kafka")).toBeInTheDocument();
    expect(screen.getByText("Cite Kafka.")).toBeInTheDocument();
    expect(screen.queryByText(/Análise inconclusiva/)).not.toBeInTheDocument();
  });

  it("separa os ajustes de redação das lacunas reais quando a análise as traz", () => {
    render(
      <AnaliseAtsResultado
        analise={{
          nota: 70,
          requisitos_faltantes: [FALTANTE],
          sugestoes: ["Docker: cite", "Kafka: sem evidência"],
          ajustes_de_redacao: ["Docker: cite"],
          lacunas: ["Kafka: sem evidência"],
        }}
      />,
    );

    expect(screen.getByText("Ajustes de redação")).toBeInTheDocument();
    expect(screen.getByText("Docker: cite")).toBeInTheDocument();
    expect(screen.getByText(/Lacunas reais/)).toBeInTheDocument();
    expect(screen.getByText("Kafka: sem evidência")).toBeInTheDocument();
  });

  it("sem nota, explica que a análise foi inconclusiva em vez de mostrar um número", () => {
    render(
      <AnaliseAtsResultado
        analise={{ nota: null, inconclusiva: true, requisitos_faltantes: [], sugestoes: [] }}
      />,
    );

    expect(screen.getByText(/Análise inconclusiva/)).toBeInTheDocument();
    expect(screen.queryByText(/de 100/)).not.toBeInTheDocument();
  });

  it("mostra os avisos de idioma, soft skill e anos fora da nota", () => {
    render(
      <AnaliseAtsResultado
        analise={{
          nota: 90,
          requisitos_faltantes: [],
          sugestoes: [],
          alertas: [
            { tipo: "IDIOMA_NAO_COMPROVADO", requisito: "espanhol" },
            { tipo: "SOFT_SKILL_SEM_EVIDENCIA", requisito: "comunicação" },
            { tipo: "ANOS_NAO_CALCULAVEIS", requisito: "" },
          ],
        }}
      />,
    );

    expect(screen.getByRole("heading", { name: "Avisos" })).toBeInTheDocument();
    expect(screen.getByText("Idioma não comprovado no currículo: espanhol.")).toBeInTheDocument();
    expect(screen.getByText("Sem evidência no currículo: comunicação.")).toBeInTheDocument();
    expect(
      screen.getByText(/não foi possível calcular os anos de experiência/i),
    ).toBeInTheDocument();
  });

  it("mostra os avisos de nível de idioma e de versão não citada", () => {
    render(
      <AnaliseAtsResultado
        analise={{
          nota: 90,
          requisitos_faltantes: [],
          sugestoes: [],
          alertas: [
            { tipo: "IDIOMA_ABAIXO_DO_NIVEL", requisito: "Inglês" },
            { tipo: "IDIOMA_SEM_NIVEL_CEFR", requisito: "Espanhol" },
            { tipo: "VERSAO_NAO_CITADA", requisito: "Java 17" },
          ],
        }}
      />,
    );

    expect(
      screen.getByText(/Inglês: o nível informado está abaixo do exigido/),
    ).toBeInTheDocument();
    expect(screen.getByText(/Espanhol: a vaga exige nível CEFR/)).toBeInTheDocument();
    expect(screen.getByText(/Java 17: a vaga pede esta versão/)).toBeInTheDocument();
  });

  it("sem avisos, não mostra a seção", () => {
    render(
      <AnaliseAtsResultado
        analise={{ nota: 90, requisitos_faltantes: [], sugestoes: [], alertas: [] }}
      />,
    );

    expect(screen.queryByRole("heading", { name: "Avisos" })).not.toBeInTheDocument();
  });

  it("mostra os anos de experiência calculados pelas datas do currículo", () => {
    render(
      <AnaliseAtsResultado
        analise={{ nota: 70, requisitos_faltantes: [], sugestoes: [], anos_calculados: 5.9 }}
      />,
    );

    expect(
      screen.getByText("Experiência em desenvolvimento calculada pelas datas: 5,9 anos."),
    ).toBeInTheDocument();
  });
});
