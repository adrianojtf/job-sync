import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { createMemoryRouter, RouterProvider } from "react-router-dom";
import { HttpApiClient } from "../../api/http-api-client";
import type { ContextoVaga, RascunhoCurriculoAdaptado } from "../../api/tipos";
import { AppProviders } from "../../app/AppProviders";
import { API_TESTE, servidorApi } from "../../test/servidor-api";
import { RevisaoCurriculoAdaptado } from "./RevisaoCurriculoAdaptado";

const rascunhoDoPerfil: RascunhoCurriculoAdaptado = {
  nome_completo: "Ana Souza",
  email: "ana@ex.com",
  linkedin: "",
  secoes: [
    { tipo: "PERFIL", titulo: "Perfil", conteudo: "Resumo da IA." },
    { tipo: "TECNOLOGIAS", titulo: "Tecnologias", conteudo: "Linguagens: Java" },
    { tipo: "FORMACAO", titulo: "Formação acadêmica", conteudo: "ADS — Estácio" },
  ],
  experiencias: [
    {
      cargo: "Dev",
      empresa: "TechCorp",
      periodo: "2024",
      conquistas: ["Conquista da IA."],
      contexto: "Contexto da IA.",
    },
  ],
  titulo_experiencias: "Experiências",
};

const rascunhoDePdf: RascunhoCurriculoAdaptado = {
  nome_completo: "Ana Souza",
  secoes: [{ tipo: "EXPERIENCIAS", titulo: "Experiências", conteudo: "Dev — TechCorp" }],
  experiencias: null,
};

const contextoVaga: ContextoVaga = {
  descricao_vaga: "Vaga Java com Kafka.",
  idioma_alvo: "en",
  analise_vaga: {
    requisitos: [
      { nome: "Java", categoria: "TECNOLOGIA", tipo: "EXPLICITO", origem: "DESCRICAO_VAGA" },
    ],
    ambiguidade: [],
    texto_original: "Vaga Java com Kafka.",
  },
};

function servirSugestoes() {
  const pedidos: { rota: string; corpo: Record<string, unknown> }[] = [];
  servidorApi.use(
    http.post(`${API_TESTE}/v1/secoes-curriculo/sugestoes`, async ({ request }) => {
      const corpo = (await request.json()) as { secao: { tipo: string } };
      pedidos.push({ rota: "secao", corpo });
      return HttpResponse.json({
        conteudo_sugerido:
          corpo.secao.tipo === "TECNOLOGIAS"
            ? "Linguagens: Java, Go\nFerramentas: Git"
            : "Seção sugerida pela IA.",
        foco: "aderencia_vaga",
      });
    }),
    http.post(`${API_TESTE}/v1/experiencias-adaptadas/sugestoes`, async ({ request }) => {
      pedidos.push({
        rota: "experiencia",
        corpo: (await request.json()) as Record<string, unknown>,
      });
      return HttpResponse.json({
        conquistas: ["Conquista sugerida.", "Outra conquista sugerida."],
        contexto: "Contexto sugerido pela IA.",
        foco: "aderencia_vaga",
      });
    }),
  );
  return pedidos;
}

function renderizar(props: Partial<Parameters<typeof RevisaoCurriculoAdaptado>[0]> = {}) {
  const aoConfirmar = vi.fn();
  const aoVoltar = vi.fn();
  const resultado = render(
    <AppProviders apiClient={new HttpApiClient({ baseUrl: API_TESTE })}>
      <RevisaoCurriculoAdaptado
        rascunho={rascunhoDoPerfil}
        contextoVaga={contextoVaga}
        gerando={false}
        aoConfirmar={aoConfirmar}
        aoVoltar={aoVoltar}
        {...props}
      />
    </AppProviders>,
  );
  return { aoConfirmar, aoVoltar, ...resultado };
}

const criticaDaAuditoria = {
  codigo: "OBRIGATORIO_SEM_EVIDENCIA" as const,
  severidade: "CRITICA" as const,
  secao: "Vaga",
  mensagem: "A vaga exige Kafka e o seu perfil não traz evidência.",
  acao: "Se você tem essa experiência, inclua-a no perfil.",
};

const atencaoDaAuditoria = {
  ...criticaDaAuditoria,
  codigo: "METRICA_FRACA" as const,
  severidade: "ATENCAO" as const,
};

describe("RevisaoCurriculoAdaptado - título sob o nome", () => {
  it("mostra o título derivado, deixa editar e confirma o que está no campo", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({
      rascunho: { ...rascunhoDoPerfil, titulo: "Engenheira de Software" },
    });

    const campo = screen.getByLabelText("Título sob o nome");
    expect(campo).toHaveValue("Engenheira de Software");
    await usuario.clear(campo);
    await usuario.type(campo, "Engenheira de Dados");
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar.mock.calls[0]?.[0].titulo).toBe("Engenheira de Dados");
  });

  it("sem título derivado o campo vem vazio e o PDF sai sem título", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar();

    expect(screen.getByLabelText("Título sob o nome")).toHaveValue("");
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar.mock.calls[0]?.[0].titulo).toBe("");
  });
});

describe("RevisaoCurriculoAdaptado - completar o perfil", () => {
  const guiaAts = { perfilIdentificador: "ana", gravarNoPerfil: true, experienciasDoPerfil: [] };
  const pergunta = {
    tipo: "PRODUTOS",
    texto: "Quais produtos ou sistemas você atendeu como Dev na TechCorp?",
    experiencia_indice: 0,
    tecnologia: null,
  };

  it("pergunta o que falta e só grava no perfil depois do clique", async () => {
    const usuario = userEvent.setup();
    let corpo: unknown;
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/perguntas-de-completude`, () =>
        HttpResponse.json({ perguntas: [pergunta] }),
      ),
      http.post(`${API_TESTE}/v1/perfil-estruturado/ana/completudes`, async ({ request }) => {
        corpo = await request.json();
        return HttpResponse.json({
          perfil_identificador: "ana",
          gravar_elucidacoes_no_perfil: true,
        });
      }),
    );
    renderizar({ guiaAts });

    await usuario.click(await screen.findByText(/pontos? para conferir/i));
    await usuario.type(screen.getByRole("textbox", { name: pergunta.texto }), "Portal, App Beta");
    expect(corpo).toBeUndefined();
    await usuario.click(screen.getByRole("button", { name: "Gravar no perfil" }));

    expect(await screen.findByText(/Gravado no perfil/)).toBeInTheDocument();
    expect(corpo).toEqual({
      confirmado: true,
      respostas: [
        { tipo: "PRODUTOS", experiencia_indice: 0, resposta: "Portal, App Beta", tecnologia: null },
      ],
    });
    expect(screen.queryByRole("textbox", { name: pergunta.texto })).not.toBeInTheDocument();
  });

  it("avisa que nada foi gravado quando o perfil tem a gravação desligada", async () => {
    const usuario = userEvent.setup();
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/perguntas-de-completude`, () =>
        HttpResponse.json({ perguntas: [pergunta] }),
      ),
      http.post(`${API_TESTE}/v1/perfil-estruturado/ana/completudes`, () =>
        HttpResponse.json({ perfil_identificador: "ana", gravar_elucidacoes_no_perfil: false }),
      ),
    );
    renderizar({ guiaAts });

    await usuario.click(await screen.findByText(/pontos? para conferir/i));
    await usuario.type(screen.getByRole("textbox", { name: pergunta.texto }), "Portal");
    await usuario.click(screen.getByRole("button", { name: "Gravar no perfil" }));

    expect(await screen.findByText(/Nada foi gravado/)).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: pergunta.texto })).toHaveValue("Portal");
  });

  it("sem perfil de origem não pergunta nada", () => {
    renderizar();

    expect(screen.queryByText("Complete o seu perfil")).not.toBeInTheDocument();
  });
});

describe("RevisaoCurriculoAdaptado - pendências antes do PDF", () => {
  it("com crítica, o botão mostra quantas restam e confirma como gerar mesmo assim", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({
      rascunho: { ...rascunhoDoPerfil, pendencias: [criticaDaAuditoria] },
    });

    expect(screen.queryByRole("button", { name: "Confirmar e gerar PDF" })).not.toBeInTheDocument();
    await usuario.click(
      screen.getByRole("button", { name: "Gerar mesmo assim (1 crítica pendente)" }),
    );

    expect(aoConfirmar).toHaveBeenCalledTimes(1);
    expect(aoConfirmar.mock.calls[0]?.[1]).toEqual({ criticasReconhecidas: true });
  });

  it("lista a pendência crítica no bloco de pontos para conferir", () => {
    renderizar({ rascunho: { ...rascunhoDoPerfil, pendencias: [criticaDaAuditoria] } });

    expect(screen.getByText(criticaDaAuditoria.mensagem)).toBeInTheDocument();
  });

  it("pendência de atenção nunca muda o botão nem exige reconhecimento", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({
      rascunho: { ...rascunhoDoPerfil, pendencias: [atencaoDaAuditoria] },
    });

    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar).toHaveBeenCalledTimes(1);
    expect(aoConfirmar.mock.calls[0]).toHaveLength(1);
  });

  it("no modo de edição o botão diz salvar mesmo assim", () => {
    renderizar({
      modo: "edicao",
      rascunho: { ...rascunhoDoPerfil, pendencias: [criticaDaAuditoria, criticaDaAuditoria] },
    });

    expect(
      screen.getByRole("button", { name: "Salvar mesmo assim (2 críticas pendentes)" }),
    ).toBeInTheDocument();
  });
});

describe("RevisaoCurriculoAdaptado", () => {
  it("mostra todas as seções do rascunho, editáveis ao mesmo tempo", () => {
    renderizar();

    expect(screen.getByRole("heading", { name: "Revise o currículo adaptado" })).toHaveFocus();
    expect(screen.getByLabelText("Nome completo")).toHaveValue("Ana Souza");
    expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA.");
    expect(screen.getByLabelText("Principais realizações")).toHaveValue("Conquista da IA.");
    expect(screen.getByLabelText("Contexto")).toHaveValue("Contexto da IA.");
    expect(screen.queryByLabelText("Descrição")).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("group", { name: "Linguagens" })).getByText("Java"),
    ).toBeInTheDocument();
    expect(screen.queryByLabelText("Tecnologias")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Formação")).toHaveValue("ADS — Estácio");
    expect(screen.queryByRole("heading", { name: "Certificações" })).not.toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /confirmar e gerar pdf/i })).toHaveLength(1);
  });

  it("confirma uma única vez com o estado editado de todas as seções", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar();

    await usuario.clear(screen.getByLabelText("Resumo profissional"));
    await usuario.type(screen.getByLabelText("Resumo profissional"), "Resumo revisado.");
    await usuario.clear(screen.getByLabelText("Principais realizações"));
    await usuario.type(screen.getByLabelText("Principais realizações"), "Primeira.{Enter}Segunda.");
    await usuario.clear(screen.getByLabelText("Contexto"));
    await usuario.type(screen.getByLabelText("Contexto"), "Contexto revisado.");
    await usuario.clear(screen.getByLabelText("Formação"));
    expect(screen.getByText("Alterações não confirmadas")).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar).toHaveBeenCalledTimes(1);
    expect(aoConfirmar).toHaveBeenCalledWith({
      ...rascunhoDoPerfil,
      titulo: "",
      secoes: [
        { tipo: "PERFIL", titulo: "Perfil", conteudo: "Resumo revisado." },
        { tipo: "FORMACAO", titulo: "Formação acadêmica", conteudo: "" },
      ],
      competencias: [{ nome: "Linguagens", tags: ["Java"] }],
      titulo_competencias: "Tecnologias",
      experiencias: [
        {
          cargo: "Dev",
          empresa: "TechCorp",
          periodo: "2024",
          conquistas: ["Primeira.", "Segunda."],
          contexto: "Contexto revisado.",
          responsabilidades: [],
          skills: [],
        },
      ],
    });
  });

  describe("lacunas de tecnologia da vaga (JOB-0044)", () => {
    const comLacunas = { ...rascunhoDoPerfil, lacunas_tecnologia: ["Kafka", "RabbitMQ"] };
    const aviso = () =>
      screen.queryByRole("region", { name: "Tecnologias da vaga fora das competências" });

    it("mostra as lacunas do rascunho com a orientação de adicionar a tag", () => {
      renderizar({ rascunho: comLacunas });

      expect(aviso()).toHaveTextContent("Kafka, RabbitMQ");
    });

    it("não mostra o aviso quando não há lacunas", () => {
      renderizar();

      expect(aviso()).not.toBeInTheDocument();
    });

    it("a lacuna some quando o usuário adiciona a tag, sem diferenciar maiúsculas e minúsculas", async () => {
      const usuario = userEvent.setup();
      renderizar({ rascunho: comLacunas });

      await usuario.type(
        within(screen.getByRole("group", { name: "Linguagens" })).getByRole("textbox", {
          name: "Nova tag",
        }),
        "kafka{Enter}",
      );

      expect(aviso()).toHaveTextContent("RabbitMQ");
      expect(aviso()).not.toHaveTextContent("Kafka");
    });

    it("o aviso desaparece quando todas as lacunas viram tags", async () => {
      const usuario = userEvent.setup();
      renderizar({ rascunho: { ...rascunhoDoPerfil, lacunas_tecnologia: ["Kafka"] } });

      await usuario.type(
        within(screen.getByRole("group", { name: "Linguagens" })).getByRole("textbox", {
          name: "Nova tag",
        }),
        "Kafka{Enter}",
      );

      expect(aviso()).not.toBeInTheDocument();
    });

    it("na edição de um currículo salvo o aviso não aparece", () => {
      renderizar({ rascunho: comLacunas, modo: "edicao" });

      expect(aviso()).not.toBeInTheDocument();
    });
  });

  describe("competências por categoria e tag", () => {
    it("o bloco chama-se Competências", () => {
      renderizar();

      expect(screen.getByRole("region", { name: "Competências" })).toBeInTheDocument();
      expect(
        screen.queryByRole("region", { name: "Tecnologias e ferramentas" }),
      ).not.toBeInTheDocument();
    });

    it("a tag removida e a criada seguem na confirmação, e a seção de texto não é enviada", async () => {
      const usuario = userEvent.setup();
      const { aoConfirmar } = renderizar();

      const linguagens = within(screen.getByRole("group", { name: "Linguagens" }));
      await usuario.click(linguagens.getByRole("button", { name: "Remover Java" }));
      await usuario.type(linguagens.getByRole("textbox", { name: "Nova tag" }), "Kotlin{Enter}");
      await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

      const enviado = aoConfirmar.mock.calls[0]?.[0];
      expect(enviado.competencias).toEqual([{ nome: "Linguagens", tags: ["Kotlin"] }]);
      expect(enviado.secoes.map((secao: { tipo: string }) => secao.tipo)).toEqual([
        "PERFIL",
        "FORMACAO",
      ]);
    });

    it("cria uma categoria nova, com nome e tags, e a envia na confirmação", async () => {
      const usuario = userEvent.setup();
      const { aoConfirmar } = renderizar();

      await usuario.click(screen.getByRole("button", { name: "Adicionar categoria" }));
      const [, nova] = screen.getAllByRole("group", { name: /Linguagens|Categoria 2/ });
      await usuario.type(
        within(nova!).getByRole("textbox", { name: "Nome da categoria" }),
        "Ferramentas",
      );
      await usuario.type(
        within(screen.getByRole("group", { name: "Ferramentas" })).getByRole("textbox", {
          name: "Nova tag",
        }),
        "Git{Enter}",
      );
      await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

      expect(aoConfirmar.mock.calls[0]?.[0].competencias).toEqual([
        { nome: "Linguagens", tags: ["Java"] },
        { nome: "Ferramentas", tags: ["Git"] },
      ]);
    });

    it("excluir todas as categorias envia competências vazias", async () => {
      const usuario = userEvent.setup();
      const { aoConfirmar } = renderizar();

      await usuario.click(screen.getByRole("button", { name: "Excluir categoria Linguagens" }));
      await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

      expect(aoConfirmar.mock.calls[0]?.[0].competencias).toEqual([]);
    });

    it("editar as tags marca o formulário como alterado", async () => {
      const usuario = userEvent.setup();
      renderizar();

      await usuario.click(
        within(screen.getByRole("group", { name: "Linguagens" })).getByRole("button", {
          name: "Remover Java",
        }),
      );

      expect(screen.getByText("Alterações não confirmadas")).toBeInTheDocument();
    });

    it("com o rascunho de PDF sem tecnologias, permite criar a primeira categoria", () => {
      renderizar({ rascunho: rascunhoDePdf });

      expect(screen.getByText("Nenhuma categoria adicionada.")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Adicionar categoria" })).toBeInTheDocument();
    });
  });

  it("não confirma com erros de validação e indica o campo", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar();

    await usuario.clear(screen.getByLabelText("Nome completo"));
    await usuario.clear(screen.getByLabelText("Cargo"));
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar).not.toHaveBeenCalled();
    expect(screen.getByText("Informe o nome completo.")).toBeInTheDocument();
    expect(screen.getByText("Informe o cargo.")).toBeInTheDocument();
    expect(screen.getByLabelText("Nome completo")).toHaveFocus();
  });

  it("permite adicionar e remover experiências no rascunho", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar();
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    await usuario.click(screen.getByRole("button", { name: "Remover experiência 1" }));
    await usuario.click(screen.getByRole("button", { name: "Adicionar experiência" }));
    await usuario.type(screen.getByLabelText("Empresa"), "Starian");
    await usuario.type(screen.getByLabelText("Cargo"), "Engenheira");
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar.mock.calls[0]?.[0].experiencias).toEqual([
      {
        cargo: "Engenheira",
        empresa: "Starian",
        periodo: "",
        conquistas: [],
        contexto: "",
        responsabilidades: [],
        skills: [],
      },
    ]);
  });

  it("mostra as experiências como texto quando a fonte é PDF", () => {
    renderizar({ rascunho: rascunhoDePdf });

    expect(screen.getByLabelText("Experiências")).toHaveValue("Dev — TechCorp");
    expect(screen.queryByRole("button", { name: "Adicionar experiência" })).not.toBeInTheDocument();
  });

  it("não exige e-mail, que pode faltar em um currículo vindo de PDF", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({ rascunho: rascunhoDePdf });

    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar).toHaveBeenCalledTimes(1);
  });

  it("volta direto para a vaga quando não há alterações", async () => {
    const usuario = userEvent.setup();
    const { aoVoltar } = renderizar();

    await usuario.click(screen.getByRole("button", { name: "Voltar para a vaga" }));

    expect(aoVoltar).toHaveBeenCalledTimes(1);
  });

  it("pede confirmação antes de descartar alterações ao voltar", async () => {
    const usuario = userEvent.setup();
    const { aoVoltar } = renderizar();

    await usuario.type(screen.getByLabelText("Resumo profissional"), " Editado.");
    await usuario.click(screen.getByRole("button", { name: "Voltar para a vaga" }));
    const dialogo = screen.getByRole("dialog", { name: "Descartar a revisão?" });
    await usuario.click(within(dialogo).getByRole("button", { name: "Cancelar" }));

    expect(aoVoltar).not.toHaveBeenCalled();
    expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA. Editado.");

    await usuario.click(screen.getByRole("button", { name: "Voltar para a vaga" }));
    await usuario.click(screen.getByRole("button", { name: "Descartar alterações" }));

    expect(aoVoltar).toHaveBeenCalledTimes(1);
  });

  it("preserva as edições quando a geração do PDF falha", async () => {
    const usuario = userEvent.setup();
    const { rerender, aoConfirmar, aoVoltar } = renderizar();

    await usuario.type(screen.getByLabelText("Resumo profissional"), " Editado.");
    rerender(
      <AppProviders apiClient={new HttpApiClient({ baseUrl: API_TESTE })}>
        <RevisaoCurriculoAdaptado
          rascunho={rascunhoDoPerfil}
          contextoVaga={contextoVaga}
          gerando={false}
          erro="Serviço indisponível."
          aoConfirmar={aoConfirmar}
          aoVoltar={aoVoltar}
        />
      </AppProviders>,
    );

    expect(screen.getByText(/Serviço indisponível\./)).toHaveTextContent(
      "Não foi possível gerar o PDF: Serviço indisponível.",
    );
    expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA. Editado.");
  });

  it("avisa que a IA pode ter estimado números quando as experiências são estruturadas", () => {
    renderizar();

    expect(screen.getByText(/A IA pode ter estimado métricas e volumes/)).toBeInTheDocument();
  });

  it("o aviso pede para conferir trocas de tecnologia e atividades citadas pela IA", () => {
    renderizar();

    expect(screen.getByText(/A IA pode ter estimado métricas e volumes/)).toHaveTextContent(
      "defender em entrevista",
    );
  });

  it("mostra as trocas de tecnologia feitas pela IA", () => {
    renderizar({
      rascunho: {
        ...rascunhoDoPerfil,
        ajustes_tecnologia: [
          {
            indice_experiencia: 0,
            cargo: "Dev",
            empresa: "TechCorp",
            original: "React",
            alvo: "Angular",
          },
        ],
      },
    });

    expect(screen.getByRole("list", { name: "Ajustes de tecnologia" })).toHaveTextContent(
      "React → Angular em Dev — TechCorp",
    );
  });

  it("não mostra a lista de ajustes quando não houve troca", () => {
    renderizar();

    expect(screen.queryByRole("list", { name: "Ajustes de tecnologia" })).not.toBeInTheDocument();
  });

  it("não mostra o aviso de números estimados quando a fonte é PDF", () => {
    renderizar({ rascunho: rascunhoDePdf });

    expect(screen.queryByText(/A IA pode ter estimado métricas e volumes/)).not.toBeInTheDocument();
  });

  it("avalia a experiência com o texto composto de conquistas e contexto atuais", async () => {
    const usuario = userEvent.setup();
    let corpoRecebido: unknown;
    const dimensao = (score: number) => ({ score, nivel: "adequado", confianca: 0.9 });
    servidorApi.use(
      http.post(`${API_TESTE}/v1/experiencias-profissionais/avaliacoes`, async ({ request }) => {
        corpoRecebido = await request.json();
        return HttpResponse.json({
          score: 74,
          clareza_escrita: dimensao(80),
          qualidade_detalhe: dimensao(60),
          aderencia_vaga: dimensao(70),
          consistencia_textual: dimensao(86),
        });
      }),
    );
    renderizar();
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));
    await usuario.type(
      screen.getByLabelText("Principais realizações"),
      "{Enter}Segunda conquista.",
    );

    await usuario.click(screen.getByRole("button", { name: "Avaliar experiência 1" }));
    const dialogo = screen.getByRole("dialog", { name: "Avaliar experiência" });
    await usuario.type(within(dialogo).getByLabelText("Descrição da vaga"), "Vaga Java");
    await usuario.click(within(dialogo).getByRole("button", { name: "Avaliar" }));
    await within(dialogo).findByText("74");

    expect(corpoRecebido).toEqual({
      experiencia: {
        empresa: "TechCorp",
        cargo: "Dev",
        periodo: "2024",
        descricao: "- Conquista da IA.\n- Segunda conquista.\nContexto da IA.",
      },
      descricao_vaga: "Vaga Java",
    });
  });

  describe("sugestões de IA", () => {
    const botao = (rotulo: string) =>
      screen.getByRole("button", { name: `Sugestões de IA para ${rotulo}` });

    it("oferece sugestão no resumo, nas tecnologias e em cada experiência, mas não na formação", async () => {
      renderizar();
      await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

      expect(botao("resumo")).toBeInTheDocument();
      expect(botao("tecnologias")).toBeInTheDocument();
      expect(botao("experiência 1")).toBeInTheDocument();
      expect(screen.getAllByRole("button", { name: /^Sugestões de IA/ })).toHaveLength(3);
    });

    it("oferece sugestão no bloco de experiências em texto quando a fonte é PDF", () => {
      renderizar({ rascunho: rascunhoDePdf });

      expect(botao("experiências")).toBeInTheDocument();
      expect(botao("tecnologias")).toBeInTheDocument();
      expect(screen.getAllByRole("button", { name: /^Sugestões de IA/ })).toHaveLength(3);
    });

    it("envia o resumo editado com o contexto da vaga e só o altera ao aplicar", async () => {
      const usuario = userEvent.setup();
      const pedidos = servirSugestoes();
      renderizar();
      await usuario.type(screen.getByLabelText("Resumo profissional"), " Editado.");

      await usuario.click(botao("resumo"));
      await screen.findByText("Seção sugerida pela IA.");

      expect(pedidos[0]).toEqual({
        rota: "secao",
        corpo: {
          secao: { tipo: "PERFIL", titulo: "Perfil", conteudo: "Resumo da IA. Editado." },
          contexto_vaga: contextoVaga,
          curriculo_atual: {
            experiencias: [
              {
                cargo: "Dev",
                empresa: "TechCorp",
                periodo: "2024",
                conquistas: ["Conquista da IA."],
                contexto: "Contexto da IA.",
                responsabilidades: [],
                skills: [],
              },
            ],
            competencias: [{ nome: "Linguagens", tags: ["Java"] }],
          },
          refino: { tentativa: 1, sugestoes_anteriores: [] },
        },
      });
      expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA. Editado.");

      await usuario.click(screen.getByRole("button", { name: "Aplicar sugestão em resumo" }));

      expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Seção sugerida pela IA.");
      expect(screen.getByLabelText("Resumo profissional")).toHaveFocus();
      expect(screen.getByText("Alterações não confirmadas")).toBeInTheDocument();
    });

    it("refaz o resumo com as experiências e competências já alteradas na tela", async () => {
      const usuario = userEvent.setup();
      const pedidos = servirSugestoes();
      renderizar();
      await usuario.type(screen.getByLabelText("Principais realizações"), "{Enter}Nova conquista.");
      await usuario.type(
        within(screen.getByRole("group", { name: "Linguagens" })).getByRole("textbox", {
          name: "Nova tag",
        }),
        "Kafka{Enter}",
      );

      await usuario.click(botao("resumo"));
      await screen.findByText("Seção sugerida pela IA.");

      const atual = pedidos[0]?.corpo.curriculo_atual as {
        experiencias: { conquistas: string[] }[];
        competencias: { nome: string; tags: string[] }[];
      };
      expect(atual.experiencias[0]?.conquistas).toEqual(["Conquista da IA.", "Nova conquista."]);
      expect(atual.competencias).toEqual([{ nome: "Linguagens", tags: ["Java", "Kafka"] }]);
    });

    it("mostra o resumo de antes e o sugerido, e só troca o texto depois de aplicar", async () => {
      const usuario = userEvent.setup();
      servirSugestoes();
      renderizar();

      await usuario.click(botao("resumo"));

      const painel = await screen.findByRole("region", { name: "Sugestão da IA para resumo" });
      expect(within(painel).getByRole("group", { name: "Antes" })).toHaveTextContent(
        "Resumo da IA.",
      );
      expect(within(painel).getByRole("group", { name: "Depois" })).toHaveTextContent(
        "Seção sugerida pela IA.",
      );
      expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA.");
    });

    it("sugere para as tecnologias sem alterar as outras seções", async () => {
      const usuario = userEvent.setup();
      const pedidos = servirSugestoes();
      renderizar();

      await usuario.click(botao("tecnologias"));
      await screen.findByText(/Ferramentas: Git/);
      await usuario.click(screen.getByRole("button", { name: "Aplicar sugestão em tecnologias" }));

      expect(pedidos[0]?.corpo).toMatchObject({
        secao: { tipo: "TECNOLOGIAS", conteudo: "Linguagens: Java" },
      });
      const linguagens = within(screen.getByRole("group", { name: "Linguagens" }));
      expect(linguagens.getByText("Go")).toBeInTheDocument();
      expect(
        within(screen.getByRole("group", { name: "Ferramentas" })).getByText("Git"),
      ).toBeInTheDocument();
      expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA.");
      expect(screen.getByLabelText("Formação")).toHaveValue("ADS — Estácio");
    });

    it("sugere conquistas e contexto novos, com a vaga, e aplica os dois campos de uma vez", async () => {
      const usuario = userEvent.setup();
      const pedidos = servirSugestoes();
      renderizar();
      await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));
      await usuario.type(screen.getByLabelText("Principais realizações"), " Editada.");
      await usuario.type(screen.getByLabelText("Contexto"), " Editado.");

      await usuario.click(botao("experiência 1"));
      const painel = await screen.findByRole("region", {
        name: "Sugestão da IA para experiência 1",
      });

      expect(pedidos[0]).toEqual({
        rota: "experiencia",
        corpo: {
          experiencia: {
            cargo: "Dev",
            empresa: "TechCorp",
            periodo: "2024",
            conquistas: ["Conquista da IA. Editada."],
            contexto: "Contexto da IA. Editado.",
            responsabilidades: [],
            skills: [],
          },
          contexto_vaga: contextoVaga,
          refino: { tentativa: 1, sugestoes_anteriores: [] },
        },
      });
      expect(painel).toHaveTextContent("Foco: aderência à vaga");
      expect(painel.querySelector("p:last-of-type")?.textContent).toBe(
        "- Conquista sugerida.\n- Outra conquista sugerida.\nContexto: Contexto sugerido pela IA.",
      );
      expect(screen.getByLabelText("Principais realizações")).toHaveValue(
        "Conquista da IA. Editada.",
      );

      await usuario.click(
        screen.getByRole("button", { name: "Aplicar sugestão em experiência 1" }),
      );

      expect(screen.getByLabelText("Principais realizações")).toHaveValue(
        "Conquista sugerida.\nOutra conquista sugerida.",
      );
      expect(screen.getByLabelText("Contexto")).toHaveValue("Contexto sugerido pela IA.");
      expect(screen.getByLabelText("Cargo")).toHaveValue("Dev");
      expect(screen.getByLabelText("Principais realizações")).toHaveFocus();
      expect(screen.getByText("Alterações não confirmadas")).toBeInTheDocument();
    });

    it("descartar a sugestão da experiência não altera os campos", async () => {
      const usuario = userEvent.setup();
      servirSugestoes();
      renderizar();
      await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

      await usuario.click(botao("experiência 1"));
      await usuario.click(
        await screen.findByRole("button", { name: "Descartar sugestão de experiência 1" }),
      );

      expect(screen.getByLabelText("Principais realizações")).toHaveValue("Conquista da IA.");
      expect(screen.getByLabelText("Contexto")).toHaveValue("Contexto da IA.");
    });

    it("a sugestão da experiência fica desabilitada sem conquistas nem contexto", async () => {
      const usuario = userEvent.setup();
      renderizar();
      await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

      await usuario.clear(screen.getByLabelText("Principais realizações"));
      await usuario.clear(screen.getByLabelText("Contexto"));

      expect(botao("experiência 1")).toBeDisabled();
    });

    it("mostra o erro da sugestão da experiência e mantém os textos", async () => {
      const usuario = userEvent.setup();
      servidorApi.use(
        http.post(`${API_TESTE}/v1/experiencias-adaptadas/sugestoes`, () =>
          HttpResponse.json(
            { type: "t", title: "Erro", status: 502, detail: "IA fora do ar.", instance: "i" },
            { status: 502 },
          ),
        ),
      );
      renderizar();
      await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

      await usuario.click(botao("experiência 1"));

      expect(await screen.findByText(/IA fora do ar\./)).toBeInTheDocument();
      expect(screen.getByLabelText("Principais realizações")).toHaveValue("Conquista da IA.");
    });

    it("mostra o erro no bloco e mantém o texto quando a IA falha", async () => {
      const usuario = userEvent.setup();
      servidorApi.use(
        http.post(`${API_TESTE}/v1/secoes-curriculo/sugestoes`, () =>
          HttpResponse.json(
            { type: "t", title: "Erro", status: 502, detail: "IA fora do ar.", instance: "i" },
            { status: 502 },
          ),
        ),
      );
      renderizar();

      await usuario.click(botao("resumo"));

      expect(await screen.findByText(/IA fora do ar\./)).toBeInTheDocument();
      expect(screen.getByLabelText("Resumo profissional")).toHaveValue("Resumo da IA.");
    });
  });
});

describe("RevisaoCurriculoAdaptado — quatro blocos", () => {
  const rascunhoComBlocos: RascunhoCurriculoAdaptado = {
    ...rascunhoDoPerfil,
    experiencias: [
      {
        cargo: "Dev",
        empresa: "TechCorp",
        periodo: "2024",
        conquistas: ["Atendi 1.000 usuários."],
        contexto: "ERP financeiro.",
        responsabilidades: ["Projetar telas", "Testar entregas"],
        skills: ["Java", "SQL"],
      },
    ],
  };
  const skills = () => within(screen.getByRole("group", { name: "Skills da experiência 1" }));

  it("mostra contexto, responsabilidades, realizações e skills da experiência", async () => {
    renderizar({ rascunho: rascunhoComBlocos });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    expect(screen.getByLabelText("Contexto")).toHaveValue("ERP financeiro.");
    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Projetar telas\nTestar entregas",
    );
    expect(screen.getByLabelText("Principais realizações")).toHaveValue("Atendi 1.000 usuários.");
    expect(skills().getByText("Java")).toBeInTheDocument();
    expect(skills().getByText("SQL")).toBeInTheDocument();
  });

  it("edita responsabilidades e skills e confirma com os quatro blocos", async () => {
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({ rascunho: rascunhoComBlocos });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    await usuario.type(
      screen.getByLabelText("Principais responsabilidades"),
      "{Enter}Mentorar o time",
    );
    await usuario.type(skills().getByLabelText("Nova skill"), "Flyway{Enter}");
    await usuario.click(skills().getByRole("button", { name: "Remover SQL" }));
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

    expect(aoConfirmar.mock.calls[0]?.[0].experiencias).toEqual([
      {
        cargo: "Dev",
        empresa: "TechCorp",
        periodo: "2024",
        conquistas: ["Atendi 1.000 usuários."],
        contexto: "ERP financeiro.",
        responsabilidades: ["Projetar telas", "Testar entregas", "Mentorar o time"],
        skills: ["Java", "Flyway"],
      },
    ]);
  });

  it("a avaliação recebe o texto composto dos quatro blocos", async () => {
    const usuario = userEvent.setup();
    let corpoRecebido: unknown;
    const dimensao = (score: number) => ({ score, nivel: "adequado", confianca: 0.9 });
    servidorApi.use(
      http.post(`${API_TESTE}/v1/experiencias-profissionais/avaliacoes`, async ({ request }) => {
        corpoRecebido = await request.json();
        return HttpResponse.json({
          score: 74,
          clareza_escrita: dimensao(80),
          qualidade_detalhe: dimensao(60),
          aderencia_vaga: dimensao(70),
          consistencia_textual: dimensao(86),
        });
      }),
    );
    renderizar({ rascunho: rascunhoComBlocos });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    await usuario.click(screen.getByRole("button", { name: "Avaliar experiência 1" }));
    const dialogo = screen.getByRole("dialog", { name: "Avaliar experiência" });
    await usuario.type(within(dialogo).getByLabelText("Descrição da vaga"), "Vaga Java");
    await usuario.click(within(dialogo).getByRole("button", { name: "Avaliar" }));
    await within(dialogo).findByText("74");

    expect(corpoRecebido).toMatchObject({
      experiencia: {
        descricao:
          "- Projetar telas\n- Testar entregas\n- Atendi 1.000 usuários.\nERP financeiro.\nJava, SQL",
      },
    });
  });

  it("a sugestão de IA envia e aplica os quatro blocos", async () => {
    const usuario = userEvent.setup();
    const pedidos: Record<string, unknown>[] = [];
    servidorApi.use(
      http.post(`${API_TESTE}/v1/experiencias-adaptadas/sugestoes`, async ({ request }) => {
        pedidos.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json({
          conquistas: ["Reduzi o fechamento em 30%."],
          contexto: "Plataforma financeira.",
          responsabilidades: ["Projetar o contas a receber"],
          skills: ["Java", "Flyway"],
          foco: "aderencia_vaga",
        });
      }),
    );
    renderizar({ rascunho: rascunhoComBlocos });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    await usuario.click(screen.getByRole("button", { name: "Sugestões de IA para experiência 1" }));
    const painel = await screen.findByRole("region", { name: "Sugestão da IA para experiência 1" });

    expect(pedidos[0]).toMatchObject({
      experiencia: {
        responsabilidades: ["Projetar telas", "Testar entregas"],
        skills: ["Java", "SQL"],
      },
    });
    expect(painel).toHaveTextContent("Responsabilidades: Projetar o contas a receber");
    expect(painel).toHaveTextContent("Skills: Java, Flyway");

    await usuario.click(screen.getByRole("button", { name: "Aplicar sugestão em experiência 1" }));

    expect(screen.getByLabelText("Principais realizações")).toHaveValue(
      "Reduzi o fechamento em 30%.",
    );
    expect(screen.getByLabelText("Contexto")).toHaveValue("Plataforma financeira.");
    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Projetar o contas a receber",
    );
    expect(skills().getByText("Flyway")).toBeInTheDocument();
    expect(skills().queryByText("SQL")).not.toBeInTheDocument();
  });

  it("rascunho salvo antes dos novos blocos abre com responsabilidades e skills vazias", async () => {
    renderizar();
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue("");
    expect(skills().queryByRole("list")).not.toBeInTheDocument();
  });
});

describe("RevisaoCurriculoAdaptado — aviso ao sair", () => {
  function renderizarComRoteador() {
    const aoVoltar = vi.fn();
    const router = createMemoryRouter(
      [
        {
          path: "/",
          element: (
            <AppProviders apiClient={new HttpApiClient({ baseUrl: API_TESTE })}>
              <RevisaoCurriculoAdaptado
                rascunho={rascunhoDoPerfil}
                contextoVaga={contextoVaga}
                gerando={false}
                aoConfirmar={vi.fn()}
                aoVoltar={aoVoltar}
              />
            </AppProviders>
          ),
        },
        { path: "/outra", element: <p>Outra tela</p> },
      ],
      { initialEntries: ["/"] },
    );
    render(<RouterProvider router={router} />);
    return { router, aoVoltar };
  }
  const sair = (router: ReturnType<typeof createMemoryRouter>) =>
    act(async () => {
      void router.navigate("/outra");
    });

  it("sem edições navega direto", async () => {
    const { router } = renderizarComRoteador();

    await sair(router);

    await waitFor(() => expect(router.state.location.pathname).toBe("/outra"));
  });

  it("com edições pergunta antes de sair da tela", async () => {
    const usuario = userEvent.setup();
    const { router } = renderizarComRoteador();
    await usuario.type(screen.getByLabelText("Resumo profissional"), " Editado.");

    await sair(router);

    expect(await screen.findByRole("dialog", { name: "Sair sem salvar?" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/");
  });

  it("o Voltar já confirmado não abre um segundo diálogo ao navegar", async () => {
    const usuario = userEvent.setup();
    const { router, aoVoltar } = renderizarComRoteador();
    await usuario.type(screen.getByLabelText("Resumo profissional"), " Editado.");
    await usuario.click(screen.getByRole("button", { name: "Voltar para a vaga" }));

    await usuario.click(screen.getByRole("button", { name: "Descartar alterações" }));
    await sair(router);

    expect(aoVoltar).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("dialog", { name: "Sair sem salvar?" })).not.toBeInTheDocument();
    await waitFor(() => expect(router.state.location.pathname).toBe("/outra"));
  });
});

describe("RevisaoCurriculoAdaptado com o ATS do rascunho", () => {
  const analisesRecebidas: Record<string, unknown>[] = [];
  const notas = [62, 71];

  function servirAts() {
    analisesRecebidas.length = 0;
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, async ({ request }) => {
        analisesRecebidas.push((await request.json()) as Record<string, unknown>);
        return HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: notas[Math.min(analisesRecebidas.length, notas.length) - 1],
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [
            {
              requisito: "Kafka",
              lacuna_real: false,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
          ],
        });
      }),
    );
  }

  it("sem a edição guiada não consulta o ATS nem mostra o painel", async () => {
    servirAts();

    renderizar();
    await new Promise((resolver) => setTimeout(resolver, 50));

    expect(analisesRecebidas).toHaveLength(0);
    expect(screen.queryByRole("region", { name: /aderência ao ats/i })).not.toBeInTheDocument();
  });

  it("analisa o rascunho ao abrir e mostra a nota e os achados com a experiência alvo", async () => {
    servirAts();

    renderizar({
      guiaAts: { perfilIdentificador: "ana", gravarNoPerfil: true, experienciasDoPerfil: [] },
    });

    const painel = await screen.findByRole("region", { name: /aderência ao ats/i });
    expect(await within(painel).findByText("62")).toBeInTheDocument();
    expect(within(painel).getByText(/Dev - TechCorp/)).toBeInTheDocument();
    expect(analisesRecebidas[0]).toMatchObject({
      descricao_vaga: "Vaga Java com Kafka.",
      idioma_alvo: "en",
      curriculo_em_edicao: { nome_completo: "Ana Souza" },
    });
  });

  it("editar e sair do campo não reavalia sozinho; o botão Reavaliar atualiza a nota e mostra a variação", async () => {
    servirAts();
    const usuario = userEvent.setup();
    renderizar({
      guiaAts: { perfilIdentificador: "ana", gravarNoPerfil: true, experienciasDoPerfil: [] },
    });
    await screen.findByText("62");

    await usuario.type(screen.getByLabelText("Resumo profissional"), " Atuo com Kafka.");
    await usuario.tab();
    await new Promise((resolver) => setTimeout(resolver, 1200));

    expect(analisesRecebidas).toHaveLength(1);
    expect(screen.getByText("62")).toBeInTheDocument();

    await usuario.click(screen.getByRole("button", { name: "Reavaliar" }));

    expect(await screen.findByText("71")).toBeInTheDocument();
    expect(screen.getByText("+9")).toBeInTheDocument();
    expect(analisesRecebidas).toHaveLength(2);
    expect(JSON.stringify(analisesRecebidas[1])).toContain("Atuo com Kafka.");
  });
});

describe("RevisaoCurriculoAdaptado — Elucidar e melhorar", () => {
  const pedidos: { rota: string; corpo: Record<string, unknown> }[] = [];
  const guiaAts = {
    perfilIdentificador: "ana",
    gravarNoPerfil: true,
    experienciasDoPerfil: [{ cargo: "Dev", empresa: "TechCorp" }],
  };

  function servirElucidacao(opcoes: { falhaPerfil?: boolean } = {}) {
    pedidos.length = 0;
    const registrar = async (rota: string, request: Request) =>
      pedidos.push({ rota, corpo: (await request.json()) as Record<string, unknown> });
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, async ({ request }) => {
        await registrar("ats", request);
        return HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: 60 + pedidos.filter((p) => p.rota === "ats").length,
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [
            {
              requisito: "Kafka",
              lacuna_real: false,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
          ],
        });
      }),
      http.post(`${API_TESTE}/v1/curriculos/elucidacoes`, async ({ request }) => {
        await registrar("perguntas", request);
        return HttpResponse.json({
          perguntas: [
            { texto: "Como você usou Kafka?", obrigatoria: true },
            { texto: "Houve um resultado mensurável?", obrigatoria: false },
          ],
        });
      }),
      http.post(`${API_TESTE}/v1/curriculos/elucidacoes/rascunhos`, async ({ request }) => {
        await registrar("redacao", request);
        return HttpResponse.json({
          itens: [
            { destino: "RESPONSABILIDADE", texto: "Usei Kafka em eventos de pagamento." },
            { destino: "SKILL", texto: "Kafka" },
          ],
        });
      }),
      http.post(
        `${API_TESTE}/v1/perfil-estruturado/ana/experiencias/0/elucidacoes`,
        async ({ request }) => {
          await registrar("perfil", request);
          return opcoes.falhaPerfil
            ? HttpResponse.json({ title: "Erro", status: 500, detail: "falhou" }, { status: 500 })
            : HttpResponse.json({ perfil_identificador: "ana" });
        },
      ),
    );
  }

  async function abrirEResponder(usuario: ReturnType<typeof userEvent.setup>) {
    await screen.findByText("61");
    await usuario.click(screen.getByRole("button", { name: "Elucidar e melhorar experiência 1" }));
    const dialogo = await screen.findByRole("dialog", { name: "Elucidar e melhorar" });
    await usuario.click(within(dialogo).getByRole("button", { name: "Gerar perguntas" }));
    await usuario.type(
      await within(dialogo).findByLabelText("Como você usou Kafka?"),
      "Em eventos de pagamento.",
    );
    await usuario.click(within(dialogo).getByRole("button", { name: "Redigir texto" }));
    return dialogo;
  }

  it("pergunta, redige, aplica no formulário, grava no perfil e reavalia o ATS", async () => {
    servirElucidacao();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    const dialogo = await abrirEResponder(usuario);
    expect(await within(dialogo).findByLabelText("Texto do item 1")).toHaveValue(
      "Usei Kafka em eventos de pagamento.",
    );
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar ao currículo" }));

    expect(await within(dialogo).findByText(/itens aplicados ao currículo/i)).toBeInTheDocument();
    await usuario.click(within(dialogo).getByRole("button", { name: "Concluir" }));
    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Usei Kafka em eventos de pagamento.",
    );
    expect(pedidos.find((p) => p.rota === "perguntas")?.corpo).toMatchObject({
      achado: { requisito: "Kafka", destino: "RESPONSABILIDADE", indice_experiencia: 0 },
      experiencia: { cargo: "Dev", empresa: "TechCorp" },
    });
    expect(pedidos.find((p) => p.rota === "redacao")?.corpo).toMatchObject({
      respostas: [
        { pergunta: "Como você usou Kafka?", resposta: "Em eventos de pagamento." },
        { pergunta: "Houve um resultado mensurável?", resposta: "" },
      ],
    });
    expect(pedidos.find((p) => p.rota === "perfil")?.corpo).toEqual({
      itens: [
        { destino: "RESPONSABILIDADE", texto: "Usei Kafka em eventos de pagamento." },
        { destino: "SKILL", texto: "Kafka" },
      ],
    });
    expect(pedidos.filter((p) => p.rota === "ats")).toHaveLength(1);
    expect(screen.getByText(/depois desta avaliação/i)).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Reavaliar" }));
    expect(await screen.findByText("+1")).toBeInTheDocument();
    expect(screen.queryByText(/depois desta avaliação/i)).not.toBeInTheDocument();
  });

  it("não aplica o item desmarcado e deixa trocar o destino", async () => {
    servirElucidacao();
    const usuario = userEvent.setup();
    renderizar({ guiaAts: { ...guiaAts, gravarNoPerfil: false } });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    const dialogo = await abrirEResponder(usuario);
    await within(dialogo).findByLabelText("Texto do item 1");
    await usuario.click(within(dialogo).getByLabelText("Aplicar item 2"));
    await usuario.selectOptions(within(dialogo).getByLabelText("Destino do item 1"), "CONQUISTA");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar ao currículo" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(screen.getByLabelText("Principais realizações")).toHaveValue(
      "Conquista da IA.\nUsei Kafka em eventos de pagamento.",
    );
    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue("");
    expect(pedidos.some((p) => p.rota === "perfil")).toBe(false);
  });

  it("falha ao gravar no perfil mantém o texto aplicado e avisa", async () => {
    servirElucidacao({ falhaPerfil: true });
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    const dialogo = await abrirEResponder(usuario);
    await within(dialogo).findByLabelText("Texto do item 1");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar ao currículo" }));

    expect(
      await within(dialogo).findByText(/não foi possível gravar no perfil/i),
    ).toBeInTheDocument();
    await usuario.click(within(dialogo).getByRole("button", { name: "Concluir" }));
    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Usei Kafka em eventos de pagamento.",
    );
  });

  it("a pergunta obrigatória sem resposta impede de redigir", async () => {
    servirElucidacao();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));
    await screen.findByText("61");

    await usuario.click(screen.getByRole("button", { name: "Elucidar e melhorar experiência 1" }));
    const dialogo = await screen.findByRole("dialog", { name: "Elucidar e melhorar" });
    await usuario.click(within(dialogo).getByRole("button", { name: "Gerar perguntas" }));
    await within(dialogo).findByLabelText("Como você usou Kafka?");

    expect(within(dialogo).getByRole("button", { name: "Redigir texto" })).toBeDisabled();
  });

  it("sem achados para a seção avisa que o ATS não apontou nada", async () => {
    servirElucidacao();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    await screen.findByText("61");

    await usuario.click(screen.getByRole("button", { name: "Elucidar e melhorar tecnologias" }));

    const dialogo = await screen.findByRole("dialog", { name: "Elucidar e melhorar" });
    expect(within(dialogo).getByText(/não apontou nada a elucidar/i)).toBeInTheDocument();
    expect(within(dialogo).getByRole("button", { name: "Gerar perguntas" })).toBeDisabled();
  });
});

describe("RevisaoCurriculoAdaptado — adição rápida de skill", () => {
  const pedidos: { rota: string; corpo: Record<string, unknown> }[] = [];
  const guiaAts = {
    perfilIdentificador: "ana",
    gravarNoPerfil: true,
    experienciasDoPerfil: [{ cargo: "Dev", empresa: "TechCorp" }],
  };
  const rascunho: RascunhoCurriculoAdaptado = {
    ...rascunhoDoPerfil,
    experiencias: [
      {
        cargo: "Dev",
        empresa: "TechCorp",
        periodo: "2024",
        conquistas: ["Conquista da IA."],
        contexto: "Contexto da IA.",
        responsabilidades: ["Manter APIs de pagamento.", "Revisar código."],
        skills: ["Java"],
      },
    ],
  };
  const PROPOSTA = {
    indice_experiencia: 0,
    indice_responsabilidade: 0,
    original: "Manter APIs de pagamento.",
    reescrita: "Manter APIs de pagamento usando Redis.",
  };

  function servir(
    opcoes: { propostas?: unknown[]; falhaIa?: boolean; naoEncontrada?: boolean } = {},
  ) {
    pedidos.length = 0;
    const registrar = async (rota: string, request: Request) =>
      pedidos.push({ rota, corpo: (await request.json()) as Record<string, unknown> });
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, async ({ request }) => {
        await registrar("ats", request);
        return HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: 50 + pedidos.filter((p) => p.rota === "ats").length,
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [
            {
              requisito: "Redis",
              lacuna_real: true,
              destino: "SKILL",
              tipo_evidencia: "USO",
              indice_experiencia: null,
            },
            {
              requisito: "Docker",
              lacuna_real: false,
              destino: "SKILL",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
            {
              requisito: "Code review",
              lacuna_real: false,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
          ],
        });
      }),
      http.post(`${API_TESTE}/v1/curriculos/encaixes-de-skill`, async ({ request }) => {
        await registrar("propostas", request);
        return opcoes.falhaIa
          ? HttpResponse.json({ title: "IA", status: 502, detail: "indisponível" }, { status: 502 })
          : HttpResponse.json({ propostas: opcoes.propostas ?? [PROPOSTA] });
      }),
      http.post(
        `${API_TESTE}/v1/perfil-estruturado/ana/experiencias/0/adicoes-de-skill`,
        async ({ request }) => {
          await registrar("perfil", request);
          return HttpResponse.json({
            perfil: { perfil_identificador: "ana" },
            substituicoes_nao_encontradas: opcoes.naoEncontrada ? [PROPOSTA.original] : [],
          });
        },
      ),
    );
  }

  const abrir = async (usuario: ReturnType<typeof userEvent.setup>, skill: string) => {
    await screen.findByText("51");
    await usuario.click(screen.getByRole("button", { name: `Adicionar ${skill} ao currículo` }));
    return screen.findByRole("dialog", { name: `Adicionar ${skill} ao currículo` });
  };

  it("o + aparece nos pontos de skill e de responsabilidade", async () => {
    servir();
    renderizar({ rascunho, guiaAts });
    await screen.findByText("51");

    expect(
      screen.getByRole("button", { name: "Adicionar Redis ao currículo" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Adicionar Docker ao currículo" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Adicionar Code review ao currículo" }),
    ).toBeInTheDocument();
  });

  it("ajuste de redação: a experiência apontada vem marcada; mostra antes e depois e aplica o que foi aceito", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    const dialogo = await abrir(usuario, "Docker");
    expect(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" })).toBeChecked();
    await usuario.click(within(dialogo).getByRole("button", { name: "Ver propostas" }));
    expect(await within(dialogo).findByText("Manter APIs de pagamento.")).toBeInTheDocument();
    expect(within(dialogo).getByText("Manter APIs de pagamento usando Redis.")).toBeInTheDocument();
    const aceitar = within(dialogo).getByRole("checkbox", { name: /aceitar a reescrita/i });
    expect(aceitar).not.toBeChecked();
    await usuario.click(aceitar);
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Manter APIs de pagamento usando Redis.\nRevisar código.",
    );
    expect(
      within(screen.getByRole("group", { name: "Skills da experiência 1" })).getByText("Docker"),
    ).toBeInTheDocument();
    expect(pedidos.find((p) => p.rota === "propostas")?.corpo).toMatchObject({
      skill: "Docker",
      experiencias: [
        {
          indice: 0,
          cargo: "Dev",
          empresa: "TechCorp",
          responsabilidades: ["Manter APIs de pagamento.", "Revisar código."],
        },
      ],
    });
    expect(pedidos.find((p) => p.rota === "perfil")?.corpo).toEqual({
      skill: "Docker",
      substituicoes: [{ original: PROPOSTA.original, nova: PROPOSTA.reescrita }],
    });
    expect(pedidos.filter((p) => p.rota === "ats")).toHaveLength(1);
    expect(screen.getByText(/depois desta avaliação/i)).toBeInTheDocument();
    await usuario.click(screen.getByRole("button", { name: "Reavaliar" }));
    expect(await screen.findByText("+1")).toBeInTheDocument();
    expect(screen.queryByText(/depois desta avaliação/i)).not.toBeInTheDocument();
  });

  it("recusar a reescrita adiciona só a skill", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    const dialogo = await abrir(usuario, "Docker");
    await usuario.click(within(dialogo).getByRole("button", { name: "Ver propostas" }));
    await within(dialogo).findByText("Manter APIs de pagamento usando Redis.");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Manter APIs de pagamento.\nRevisar código.",
    );
    expect(
      within(screen.getByRole("group", { name: "Skills da experiência 1" })).getByText("Docker"),
    ).toBeInTheDocument();
    expect(pedidos.find((p) => p.rota === "perfil")?.corpo).toEqual({
      skill: "Docker",
      substituicoes: [],
    });
  });

  it("lacuna real: nenhuma experiência vem marcada e a confirmação é obrigatória", async () => {
    servir({ propostas: [] });
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "Redis");
    expect(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" })).not.toBeChecked();
    await usuario.click(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" }));
    const continuar = within(dialogo).getByRole("button", { name: "Ver propostas" });
    expect(continuar).toBeDisabled();

    await usuario.click(
      within(dialogo).getByRole("checkbox", { name: /confirmo que usei redis/i }),
    );
    expect(continuar).toBeEnabled();
    await usuario.click(continuar);

    expect(
      await within(dialogo).findByText(/nenhuma responsabilidade comporta redis/i),
    ).toBeInTheDocument();
  });

  it("sem experiência marcada a skill entra só nas competências, sem consultar a IA", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "Redis");
    await usuario.click(
      within(dialogo).getByRole("checkbox", { name: /confirmo que usei redis/i }),
    );
    await usuario.click(
      within(dialogo).getByRole("button", { name: "Aplicar só nas tecnologias" }),
    );
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(
      within(screen.getByRole("group", { name: "Tecnologias" })).getByText("Redis"),
    ).toBeInTheDocument();
    expect(pedidos.some((p) => p.rota === "propostas" || p.rota === "perfil")).toBe(false);
  });

  it("IA indisponível avisa e ainda deixa adicionar a skill", async () => {
    servir({ falhaIa: true });
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });
    await userEvent.click(screen.getByRole("button", { name: "Expandir todas" }));

    const dialogo = await abrir(usuario, "Docker");
    await usuario.click(within(dialogo).getByRole("button", { name: "Ver propostas" }));
    expect(
      await within(dialogo).findByText(/não foi possível gerar as propostas/i),
    ).toBeInTheDocument();
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(
      within(screen.getByRole("group", { name: "Skills da experiência 1" })).getByText("Docker"),
    ).toBeInTheDocument();
  });

  it("avisa quando o texto original não foi achado no perfil", async () => {
    servir({ naoEncontrada: true });
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "Docker");
    await usuario.click(within(dialogo).getByRole("button", { name: "Ver propostas" }));
    await usuario.click(
      await within(dialogo).findByRole("checkbox", { name: /aceitar a reescrita/i }),
    );
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));

    expect(
      await within(dialogo).findByText(/não foi encontrada no seu perfil/i),
    ).toBeInTheDocument();
  });

  it("com a gravação no perfil desligada não chama o perfil", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts: { ...guiaAts, gravarNoPerfil: false } });

    const dialogo = await abrir(usuario, "Docker");
    await usuario.click(within(dialogo).getByRole("button", { name: "Ver propostas" }));
    await within(dialogo).findByText("Manter APIs de pagamento usando Redis.");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(pedidos.some((p) => p.rota === "perfil")).toBe(false);
  });

  it("cancelar devolve o foco ao botão +", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "Docker");
    await usuario.click(within(dialogo).getByRole("button", { name: "Cancelar" }));

    expect(screen.getByRole("button", { name: "Adicionar Docker ao currículo" })).toHaveFocus();
  });
});

describe("RevisaoCurriculoAdaptado — adição rápida de responsabilidade", () => {
  const pedidos: { rota: string; corpo: Record<string, unknown> }[] = [];
  const guiaAts = {
    perfilIdentificador: "ana",
    gravarNoPerfil: true,
    experienciasDoPerfil: [{ cargo: "Dev", empresa: "TechCorp" }],
  };
  const rascunho: RascunhoCurriculoAdaptado = {
    ...rascunhoDoPerfil,
    experiencias: [
      {
        cargo: "Dev",
        empresa: "TechCorp",
        periodo: "2024",
        conquistas: ["Conquista da IA."],
        contexto: "Contexto da IA.",
        responsabilidades: ["Manter APIs de pagamento."],
        skills: [],
      },
    ],
  };

  function servir() {
    pedidos.length = 0;
    const registrar = async (rota: string, request: Request) =>
      pedidos.push({ rota, corpo: (await request.json()) as Record<string, unknown> });
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, async ({ request }) => {
        await registrar("ats", request);
        return HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: 50 + pedidos.filter((p) => p.rota === "ats").length,
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [
            {
              requisito: "desenvolvimento de apis",
              lacuna_real: false,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
            {
              requisito: "documentacao tecnica",
              lacuna_real: true,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: null,
            },
          ],
        });
      }),
      http.post(
        `${API_TESTE}/v1/perfil-estruturado/ana/experiencias/0/elucidacoes`,
        async ({ request }) => {
          await registrar("perfil", request);
          return HttpResponse.json({ perfil_identificador: "ana" });
        },
      ),
      http.post(`${API_TESTE}/v1/curriculos/itens/sugestoes`, async ({ request }) => {
        await registrar("item", request);
        return HttpResponse.json({
          texto_sugerido: "Desenvolvi APIs REST para o time de pagamentos.",
          foco: "aderencia_vaga",
        });
      }),
    );
  }

  const abrir = async (usuario: ReturnType<typeof userEvent.setup>, requisito: string) => {
    await screen.findByText("51");
    await usuario.click(
      screen.getByRole("button", { name: `Adicionar ${requisito} ao currículo` }),
    );
    return screen.findByRole("dialog", { name: `Adicionar ${requisito} ao currículo` });
  };

  it("ajuste de redação: a experiência apontada vem marcada e o texto vem pronto para editar", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");

    expect(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" })).toBeChecked();
    expect(within(dialogo).getByLabelText("Texto da responsabilidade")).toHaveValue(
      "Desenvolvimento de apis.",
    );
  });

  it("a primeira sugestão da IA vem sozinha, com antes e depois, e só entra no texto ao aplicar", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");

    const painel = await within(dialogo).findByRole("region", {
      name: "Sugestão da IA para responsabilidade",
    });
    expect(within(painel).getByRole("group", { name: "Antes" })).toHaveTextContent(
      "Desenvolvimento de apis.",
    );
    expect(within(painel).getByRole("group", { name: "Depois" })).toHaveTextContent(
      "Desenvolvi APIs REST para o time de pagamentos.",
    );
    expect(within(dialogo).getByLabelText("Texto da responsabilidade")).toHaveValue(
      "Desenvolvimento de apis.",
    );
    expect(pedidos.find((p) => p.rota === "item")?.corpo).toMatchObject({
      destino: "RESPONSABILIDADE",
      texto: "Desenvolvimento de apis.",
      requisito: "desenvolvimento de apis",
      descricao_vaga: contextoVaga.descricao_vaga,
      idioma_alvo: "en",
      nome_completo: "Ana Souza",
      experiencia: {
        cargo: "Dev",
        empresa: "TechCorp",
        responsabilidades: ["Manter APIs de pagamento."],
      },
      refino: { tentativa: 1, sugestoes_anteriores: [] },
    });

    await usuario.click(
      within(dialogo).getByRole("button", { name: "Aplicar sugestão em responsabilidade" }),
    );

    expect(within(dialogo).getByLabelText("Texto da responsabilidade")).toHaveValue(
      "Desenvolvi APIs REST para o time de pagamentos.",
    );
  });

  it("o botão melhora o que o usuário escreveu, na tentativa seguinte", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });
    const dialogo = await abrir(usuario, "desenvolvimento de apis");
    await within(dialogo).findByRole("region", { name: "Sugestão da IA para responsabilidade" });
    const texto = within(dialogo).getByLabelText("Texto da responsabilidade");
    await usuario.clear(texto);
    await usuario.type(texto, "Fiz APIs");

    await usuario.click(
      within(dialogo).getByRole("button", { name: "Sugestões de IA para responsabilidade" }),
    );

    await waitFor(() => expect(pedidos.filter((p) => p.rota === "item")).toHaveLength(2));
    expect(pedidos.filter((p) => p.rota === "item")[1]?.corpo).toMatchObject({
      texto: "Fiz APIs",
      refino: {
        tentativa: 2,
        sugestoes_anteriores: ["Desenvolvi APIs REST para o time de pagamentos."],
      },
    });
  });

  it("se a IA falhar, avisa e o usuário continua podendo escrever e aplicar", async () => {
    servir();
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/itens/sugestoes`, () =>
        HttpResponse.json(
          { title: "Erro", status: 502, detail: "IA fora do ar." },
          { status: 502 },
        ),
      ),
    );
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");

    expect(
      await within(dialogo).findByText(/Não foi possível gerar a sugestão/),
    ).toBeInTheDocument();
    expect(within(dialogo).getByRole("button", { name: "Aplicar" })).toBeEnabled();
  });

  it("mostra as experiências uma por linha", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");

    const lista = within(dialogo).getByRole("list", { name: /Experiências em que você fiz/ });
    expect(within(lista).getAllByRole("listitem")).toHaveLength(1);
    expect(within(lista).getByRole("checkbox", { name: "Dev - TechCorp" })).toBeChecked();
  });

  it("adiciona o texto editado como nova responsabilidade, grava no perfil e avisa que a nota ficou desatualizada", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");
    const texto = within(dialogo).getByLabelText("Texto da responsabilidade");
    await usuario.clear(texto);
    await usuario.type(texto, "Desenvolvi APIs REST para o time de pagamentos.");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Manter APIs de pagamento.\nDesenvolvi APIs REST para o time de pagamentos.",
    );
    expect(pedidos.find((p) => p.rota === "perfil")?.corpo).toEqual({
      itens: [
        { destino: "RESPONSABILIDADE", texto: "Desenvolvi APIs REST para o time de pagamentos." },
      ],
    });
    expect(pedidos.filter((p) => p.rota === "ats")).toHaveLength(1);
    expect(screen.getByText(/depois desta avaliação/i)).toBeInTheDocument();
  });

  it("lacuna real: nada vem marcado, e marcar a experiência e confirmar são obrigatórios", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "documentacao tecnica");
    const aplicar = within(dialogo).getByRole("button", { name: "Aplicar" });
    expect(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" })).not.toBeChecked();
    expect(aplicar).toBeDisabled();

    await usuario.click(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" }));
    expect(aplicar).toBeDisabled();
    await usuario.click(
      within(dialogo).getByRole("checkbox", { name: /confirmo que fiz documentacao tecnica/i }),
    );
    expect(aplicar).toBeEnabled();
  });

  it("sem experiência marcada ou com o texto vazio não deixa aplicar", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");
    const aplicar = within(dialogo).getByRole("button", { name: "Aplicar" });
    await usuario.click(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" }));
    expect(aplicar).toBeDisabled();

    await usuario.click(within(dialogo).getByRole("checkbox", { name: "Dev - TechCorp" }));
    await usuario.clear(within(dialogo).getByLabelText("Texto da responsabilidade"));
    expect(aplicar).toBeDisabled();
  });

  it("não repete uma responsabilidade que já existe", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");
    const texto = within(dialogo).getByLabelText("Texto da responsabilidade");
    await usuario.clear(texto);
    await usuario.type(texto, "manter apis de pagamento");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Manter APIs de pagamento.",
    );
  });

  it("com a gravação no perfil desligada não chama o perfil", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts: { ...guiaAts, gravarNoPerfil: false } });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));
    await usuario.click(await within(dialogo).findByRole("button", { name: "Concluir" }));

    expect(pedidos.some((p) => p.rota === "perfil")).toBe(false);
  });

  it("falha ao gravar no perfil mantém o texto aplicado e avisa", async () => {
    servir();
    servidorApi.use(
      http.post(`${API_TESTE}/v1/perfil-estruturado/ana/experiencias/0/elucidacoes`, () =>
        HttpResponse.json({ title: "Erro", status: 500, detail: "falhou" }, { status: 500 }),
      ),
    );
    const usuario = userEvent.setup();
    renderizar({ rascunho, guiaAts });

    const dialogo = await abrir(usuario, "desenvolvimento de apis");
    await usuario.click(within(dialogo).getByRole("button", { name: "Aplicar" }));

    expect(
      await within(dialogo).findByText(/não foi possível gravar no perfil/i),
    ).toBeInTheDocument();
    await usuario.click(within(dialogo).getByRole("button", { name: "Concluir" }));
    expect(screen.getByLabelText("Principais responsabilidades")).toHaveValue(
      "Manter APIs de pagamento.\nDesenvolvimento de apis.",
    );
  });
});

describe("RevisaoCurriculoAdaptado — layout compacto", () => {
  const rascunho: RascunhoCurriculoAdaptado = {
    ...rascunhoDoPerfil,
    lacunas_tecnologia: ["Kafka"],
    ajustes_tecnologia: [
      {
        indice_experiencia: 0,
        cargo: "Dev",
        empresa: "TechCorp",
        original: "React",
        alvo: "Angular",
      },
    ],
    experiencias: [
      {
        cargo: "Dev",
        empresa: "TechCorp",
        periodo: "2024",
        conquistas: ["Conquista da IA.", "Outra conquista."],
        contexto: "Contexto da IA.",
        responsabilidades: ["Manter APIs."],
        skills: ["Java", "Kafka", "SQL"],
      },
    ],
  };

  it("reúne os avisos em um bloco recolhido que diz quantos pontos conferir", () => {
    renderizar({ rascunho });

    const resumo = screen.getByText(/3 pontos para conferir antes de gerar o PDF/);
    const bloco = resumo.closest("details");
    expect(bloco).not.toBeNull();
    expect(bloco).not.toHaveAttribute("open");
    expect(
      within(bloco!).getByText(/A IA pode ter estimado métricas e volumes/),
    ).toBeInTheDocument();
    expect(within(bloco!).getByRole("list", { name: "Ajustes de tecnologia" })).toBeInTheDocument();
    expect(within(bloco!).getByText(/Kafka/)).toBeInTheDocument();
  });

  it("não mostra o bloco de avisos quando não há nada a conferir", () => {
    renderizar({ rascunho: rascunhoDePdf });

    expect(screen.queryByText(/para conferir antes de gerar o PDF/)).not.toBeInTheDocument();
  });

  it("as experiências vêm em cartões recolhidos, com a empresa, o período e a contagem dos blocos", async () => {
    const usuario = userEvent.setup();
    renderizar({ rascunho });

    const cartao = screen.getByRole("group", { name: "Experiência 1" });
    expect(within(cartao).getByText("TechCorp")).toBeInTheDocument();
    expect(within(cartao).getByText("2024")).toBeInTheDocument();
    expect(within(cartao).getByText("1 responsabilidade")).toBeInTheDocument();
    expect(within(cartao).getByText("2 realizações")).toBeInTheDocument();
    expect(within(cartao).getByText("3 skills")).toBeInTheDocument();
    const abrir = within(cartao).getByRole("button", { name: "Editar Dev" });
    expect(abrir).toHaveAttribute("aria-expanded", "false");

    await usuario.click(abrir);

    expect(abrir).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("button", { name: "Recolher todas" })).toBeInTheDocument();
  });

  it("o cartão da experiência mostra quantos pontos do ATS apontam para ela", async () => {
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, () =>
        HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: 61,
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [
            {
              requisito: "code reviews",
              lacuna_real: false,
              destino: "RESPONSABILIDADE",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
            {
              requisito: "kafka",
              lacuna_real: false,
              destino: "SKILL",
              tipo_evidencia: "USO",
              indice_experiencia: 0,
            },
          ],
        }),
      ),
    );
    renderizar({
      rascunho,
      guiaAts: { perfilIdentificador: "ana", gravarNoPerfil: false, experienciasDoPerfil: [] },
    });

    const cartao = screen.getByRole("group", { name: "Experiência 1" });
    expect(await within(cartao).findByText("2 pontos do ATS")).toBeInTheDocument();
  });

  it("os dados pessoais ficam recolhidos e o resumo continua à vista", async () => {
    const usuario = userEvent.setup();
    renderizar({ rascunho });

    expect(screen.getByText("Ana Souza · ana@ex.com")).toBeInTheDocument();
    expect(screen.getByLabelText("Resumo profissional")).toBeVisible();
    expect(screen.getByLabelText("Nome completo")).not.toBeVisible();

    await usuario.click(screen.getByRole("button", { name: "Editar" }));

    expect(screen.getByLabelText("Nome completo")).toBeVisible();
  });

  it("com a edição guiada por ATS, a nota fica em uma lateral própria", async () => {
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, () =>
        HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: 61,
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [],
        }),
      ),
    );
    renderizar({
      rascunho,
      guiaAts: { perfilIdentificador: "ana", gravarNoPerfil: false, experienciasDoPerfil: [] },
    });

    const lateral = screen.getByRole("complementary", { name: "Painel do ATS" });
    expect(await within(lateral).findByText("61")).toBeInTheDocument();
  });

  it("sem a edição guiada por ATS, não há lateral", () => {
    renderizar({ rascunho });

    expect(screen.queryByRole("complementary")).not.toBeInTheDocument();
  });

  describe("formação, certificações e idiomas", () => {
    const comOutras: RascunhoCurriculoAdaptado = {
      ...rascunho,
      secoes: [
        ...rascunho.secoes,
        { tipo: "IDIOMAS", titulo: "Idiomas", conteudo: "Português (nativo)\nInglês (avançado)" },
      ],
    };

    it("ficam em linhas recolhidas de um único painel, com a primeira linha como resumo", () => {
      renderizar({ rascunho: comOutras });

      const painel = screen.getByRole("region", { name: "Formação, certificações e idiomas" });
      const formacao = within(painel).getByRole("button", { name: /Formação/ });
      const idiomas = within(painel).getByRole("button", { name: /Idiomas/ });
      expect(formacao).toHaveAttribute("aria-expanded", "false");
      expect(formacao).toHaveTextContent("ADS — Estácio");
      expect(idiomas).toHaveTextContent("Português (nativo)");
      expect(
        within(painel).queryByRole("button", { name: /Certificações/ }),
      ).not.toBeInTheDocument();
      expect(screen.getByLabelText("Formação")).not.toBeVisible();
    });

    it("abrem para editar e o texto editado vai no rascunho confirmado", async () => {
      const usuario = userEvent.setup();
      const { aoConfirmar } = renderizar({ rascunho: comOutras });

      await usuario.click(screen.getByRole("button", { name: /Formação/ }));
      const campo = screen.getByLabelText("Formação");
      expect(campo).toBeVisible();
      await usuario.clear(campo);
      await usuario.type(campo, "Engenharia — USP");
      await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));

      const enviado = aoConfirmar.mock.calls[0]![0] as RascunhoCurriculoAdaptado;
      expect(enviado.secoes).toContainEqual({
        tipo: "FORMACAO",
        titulo: "Formação acadêmica",
        conteudo: "Engenharia — USP",
      });
    });

    it("sem nenhuma das três seções, o painel não aparece", () => {
      renderizar({
        rascunho: { ...rascunho, secoes: rascunho.secoes.filter((s) => s.tipo === "PERFIL") },
      });

      expect(
        screen.queryByRole("region", { name: "Formação, certificações e idiomas" }),
      ).not.toBeInTheDocument();
    });
  });
});

describe("RevisaoCurriculoAdaptado — coerência do currículo (JOB-0052)", () => {
  const guiaAts = {
    perfilIdentificador: "ana",
    gravarNoPerfil: true,
    experienciasDoPerfil: [],
  };
  const pedidos: Record<string, unknown>[] = [];

  function servir(
    respostas: (() => Response | Promise<Response>)[] = [
      () => HttpResponse.json(avaliacaoApi(72, 85)),
    ],
  ) {
    pedidos.length = 0;
    servidorApi.use(
      http.post(`${API_TESTE}/v1/curriculos/em-edicao/analises-ats`, () =>
        HttpResponse.json({
          nome_completo: "Ana Souza",
          nota: 60,
          requisitos_faltantes: [],
          sugestoes: [],
          achados: [],
        }),
      ),
      http.post(`${API_TESTE}/v1/curriculos/avaliacoes-coerencia`, async ({ request }) => {
        pedidos.push((await request.json()) as Record<string, unknown>);
        return (
          respostas.at(Math.min(pedidos.length, respostas.length) - 1)?.() ?? HttpResponse.error()
        );
      }),
    );
  }

  function avaliacaoApi(scoreGeral: number, scoreResumo: number) {
    return {
      score_geral: scoreGeral,
      secoes: [
        {
          tipo: "resumo",
          rotulo: "Resumo",
          score: scoreResumo,
          sinalizada: scoreResumo < 60,
          dimensoes: {},
          acoes_sugeridas: scoreResumo < 60 ? ["Confira o perfil."] : [],
        },
        {
          tipo: "experiencia",
          rotulo: "Experiência: Dev na TechCorp",
          score: 80,
          sinalizada: false,
          dimensoes: {},
          acoes_sugeridas: [],
        },
        {
          tipo: "competencias",
          rotulo: "Competências",
          score: 80,
          sinalizada: false,
          dimensoes: {},
          acoes_sugeridas: [],
        },
        {
          tipo: "rascunho_inteiro",
          rotulo: "Rascunho inteiro",
          score: 80,
          sinalizada: false,
          dimensoes: {},
          acoes_sugeridas: [],
        },
      ],
    };
  }

  it("sem a edição guiada pelo perfil, não mostra o painel nem o botão", () => {
    servir();

    renderizar({ rascunho: rascunhoDePdf });

    expect(
      screen.queryByRole("region", { name: /coerência do currículo/i }),
    ).not.toBeInTheDocument();
  });

  it("não avalia ao abrir nem ao editar: só quando o usuário clica em Avaliar", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    await screen.findByRole("region", { name: /coerência do currículo/i });

    await usuario.type(screen.getByLabelText("Resumo profissional"), " Mais texto.");
    await usuario.tab();
    await new Promise((resolver) => setTimeout(resolver, 100));

    expect(pedidos).toHaveLength(0);
  });

  it("Avaliar envia o perfil, a vaga e o rascunho com as edições, e mostra o resultado", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.type(screen.getByLabelText("Resumo profissional"), " Atuo com Kafka.");

    await usuario.click(screen.getByRole("button", { name: "Avaliar" }));

    const painel = screen.getByRole("region", { name: /coerência do currículo/i });
    expect(await within(painel).findByText("72")).toBeInTheDocument();
    expect(pedidos[0]).toMatchObject({
      perfil_identificador: "ana",
      descricao_vaga: "Vaga Java com Kafka.",
      idioma_alvo: "en",
    });
    expect(JSON.stringify(pedidos[0])).toContain("Atuo com Kafka.");
    expect(within(painel).getByText("Experiência: Dev na TechCorp")).toBeInTheDocument();
  });

  it("editar uma seção depois da avaliação marca só ela como desatualizada", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));
    await within(painel).findByText("72");

    await usuario.type(screen.getByLabelText("Resumo profissional"), " Mais.");

    const itens = within(painel).getAllByRole("listitem");
    expect(itens[0]).toHaveTextContent(/desatualizada/i);
    expect(itens[1]).not.toHaveTextContent(/desatualizada/i);
    expect(within(painel).getByText(/avaliação desatualizada/i)).toBeInTheDocument();
  });

  it("Reavaliar atualiza o score, mostra a variação e limpa a desatualização", async () => {
    servir([
      () => HttpResponse.json(avaliacaoApi(72, 85)),
      () => HttpResponse.json(avaliacaoApi(80, 90)),
    ]);
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));
    await within(painel).findByText("72");
    await usuario.type(screen.getByLabelText("Resumo profissional"), " Mais.");

    await usuario.click(within(painel).getByRole("button", { name: "Reavaliar" }));

    expect(await within(painel).findByText("80")).toBeInTheDocument();
    expect(within(painel).getByText("+8")).toBeInTheDocument();
    expect(within(painel).queryByText(/desatualizada/i)).not.toBeInTheDocument();
  });

  it("clicar na seção leva o foco ao campo do resumo", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));
    await within(painel).findByText("72");

    await usuario.click(within(painel).getByRole("button", { name: "Resumo" }));

    expect(screen.getByLabelText("Resumo profissional")).toHaveFocus();
  });

  it("clicar na experiência leva o foco ao cartão dela", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));
    await within(painel).findByText("72");

    await usuario.click(
      within(painel).getByRole("button", { name: /experiência: dev na techcorp/i }),
    );

    const cartao = screen.getByRole("group", { name: "Experiência 1" });
    expect(cartao.contains(document.activeElement)).toBe(true);
  });

  it("clicar em Competências leva o foco ao editor delas", async () => {
    servir();
    const usuario = userEvent.setup();
    renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));
    await within(painel).findByText("72");

    await usuario.click(within(painel).getByRole("button", { name: "Competências" }));

    const [editor] = screen.getAllByRole("region", { name: "Competências" });
    expect(editor?.contains(document.activeElement)).toBe(true);
  });

  it("score baixo nunca impede confirmar e gerar o PDF", async () => {
    servir([() => HttpResponse.json(avaliacaoApi(30, 10))]);
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });
    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));
    await within(painel).findByText("30");
    expect(within(painel).getByText("Confira o perfil.")).toBeInTheDocument();

    const confirmar = screen.getByRole("button", { name: "Confirmar e gerar PDF" });
    expect(confirmar).toBeEnabled();
    await usuario.click(confirmar);

    await waitFor(() => expect(aoConfirmar).toHaveBeenCalledTimes(1));
  });

  it("explica quando o serviço está indisponível e deixa continuar editando", async () => {
    servir([
      () =>
        HttpResponse.json(
          { title: "Avaliação de coerência indisponível", status: 502 },
          { status: 502, headers: { "content-type": "application/problem+json" } },
        ),
    ]);
    const usuario = userEvent.setup();
    const { aoConfirmar } = renderizar({ guiaAts });
    const painel = await screen.findByRole("region", { name: /coerência do currículo/i });

    await usuario.click(within(painel).getByRole("button", { name: "Avaliar" }));

    expect(await within(painel).findByRole("alert")).toHaveTextContent(/indisponível/i);
    await usuario.click(screen.getByRole("button", { name: "Confirmar e gerar PDF" }));
    await waitFor(() => expect(aoConfirmar).toHaveBeenCalledTimes(1));
  });
});
