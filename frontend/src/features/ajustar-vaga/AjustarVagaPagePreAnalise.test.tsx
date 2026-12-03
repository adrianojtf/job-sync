import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { servirDadosBase } from "../../test/fixtures";
import { API_TESTE, renderizarApp } from "../../test/renderizar-app";
import { servidorApi } from "../../test/servidor-api";

const VAGA =
  "We are looking for a senior backend engineer to design and maintain payment services. " +
  "You will work with Java, Spring Boot and Kafka in a distributed team and own technical decisions. " +
  "Strong communication skills in English are required.";

function servirPreAnalise(resposta: () => Response | Promise<Response>) {
  const corpos: Record<string, unknown>[] = [];
  servirDadosBase();
  servidorApi.use(
    http.post(`${API_TESTE}/v1/vagas/pre-analises`, async ({ request }) => {
      corpos.push((await request.json()) as Record<string, unknown>);
      return resposta();
    }),
    http.post(`${API_TESTE}/v1/vagas/deteccoes-de-idioma`, () =>
      HttpResponse.json({ idioma: "en", confianca: 0.9, detectado: true }),
    ),
  );
  return corpos;
}

async function colarDescricao(texto: string) {
  const campo = await screen.findByLabelText("Descrição da vaga");
  await userEvent.click(campo);
  await userEvent.paste(texto);
}

describe("Ajustar para uma vaga — pré-análise da vaga", () => {
  it("pré-analisa a descrição colada uma única vez", async () => {
    const corpos = servirPreAnalise(() => new HttpResponse(null, { status: 202 }));
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });

    await colarDescricao(VAGA);

    await waitFor(() => expect(corpos).toHaveLength(1), { timeout: 3000 });
    await new Promise((resolver) => setTimeout(resolver, 1200));
    expect(corpos).toEqual([{ descricao_vaga: VAGA }]);
  });

  it("não mostra nada ao candidato quando o limite foi atingido", async () => {
    const corpos = servirPreAnalise(() =>
      HttpResponse.json(
        {
          type: "t",
          title: "Limite de leituras de vaga atingido",
          status: 429,
          detail: "Você atingiu o limite de leituras.",
          instance: "i",
        },
        { status: 429 },
      ),
    );
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });

    await colarDescricao(VAGA);

    await waitFor(() => expect(corpos).toHaveLength(1), { timeout: 3000 });
    await new Promise((resolver) => setTimeout(resolver, 200));
    expect(screen.getByRole("alert")).toBeEmptyDOMElement();
    expect(screen.queryByText(/limite/i)).not.toBeInTheDocument();
  });

  it("segue sem a pré-análise quando ela falha", async () => {
    const corpos = servirPreAnalise(() => HttpResponse.error());
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });

    await colarDescricao(VAGA);

    await waitFor(() => expect(corpos).toHaveLength(1), { timeout: 3000 });
    expect(screen.getByRole("alert")).toBeEmptyDOMElement();
    expect(screen.getByRole("button", { name: "Gerar currículo adaptado" })).toBeEnabled();
  });

  it("não pré-analisa uma descrição curta", async () => {
    const corpos = servirPreAnalise(() => new HttpResponse(null, { status: 202 }));
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });

    await colarDescricao("Java, Kafka e AWS.");
    await new Promise((resolver) => setTimeout(resolver, 1200));

    expect(corpos).toEqual([]);
  });
});
