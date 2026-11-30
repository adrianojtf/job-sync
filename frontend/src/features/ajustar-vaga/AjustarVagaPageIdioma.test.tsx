import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { servirDadosBase } from "../../test/fixtures";
import { API_TESTE, renderizarApp } from "../../test/renderizar-app";
import { servidorApi } from "../../test/servidor-api";

const VAGA_EM_INGLES =
  "We are looking for a senior backend engineer to design and maintain payment services. " +
  "You will work with Java, Spring Boot and Kafka in a distributed team and own technical decisions. " +
  "Strong communication skills in English are required.";

function servirDeteccao(resposta: { idioma: "pt" | "en"; confianca: number; detectado: boolean }) {
  const corpos: Record<string, unknown>[] = [];
  servirDadosBase();
  servidorApi.use(
    http.post(`${API_TESTE}/v1/vagas/deteccoes-de-idioma`, async ({ request }) => {
      corpos.push((await request.json()) as Record<string, unknown>);
      return HttpResponse.json(resposta);
    }),
  );
  return corpos;
}

async function colarDescricao(texto: string) {
  const campo = await screen.findByLabelText("Descrição da vaga");
  await userEvent.click(campo);
  await userEvent.paste(texto);
}

describe("Ajustar para uma vaga — idioma padrão do currículo", () => {
  it("abre o seletor em português e passa para inglês quando a vaga está em inglês", async () => {
    const corpos = servirDeteccao({ idioma: "en", confianca: 0.93, detectado: true });
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });
    const seletor = await screen.findByLabelText("Idioma do currículo");
    expect(seletor).toHaveValue("pt");

    await colarDescricao(VAGA_EM_INGLES);

    await waitFor(() => expect(seletor).toHaveValue("en"), { timeout: 3000 });
    expect(corpos).toEqual([{ descricao_vaga: VAGA_EM_INGLES }]);
    expect(await screen.findByText(/Idioma detectado na vaga: inglês/)).toBeInTheDocument();
  });

  it("não troca o idioma que o usuário escolheu antes da detecção", async () => {
    const corpos = servirDeteccao({ idioma: "en", confianca: 0.93, detectado: true });
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });
    const seletor = await screen.findByLabelText("Idioma do currículo");
    await userEvent.selectOptions(seletor, "pt");

    await colarDescricao(VAGA_EM_INGLES);

    await waitFor(() => expect(corpos).toHaveLength(1), { timeout: 3000 });
    expect(seletor).toHaveValue("pt");
    expect(screen.queryByText(/Idioma detectado na vaga/)).not.toBeInTheDocument();
  });

  it("mantém o português quando a detecção não foi possível", async () => {
    const corpos = servirDeteccao({ idioma: "pt", confianca: 0.2, detectado: false });
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });
    const seletor = await screen.findByLabelText("Idioma do currículo");

    await colarDescricao(VAGA_EM_INGLES);

    await waitFor(() => expect(corpos).toHaveLength(1), { timeout: 3000 });
    expect(seletor).toHaveValue("pt");
    expect(screen.queryByText(/Idioma detectado na vaga/)).not.toBeInTheDocument();
  });

  it("não consulta a detecção para uma descrição curta", async () => {
    servirDadosBase();
    renderizarApp({ caminho: "/ajustar-vaga", perfil: "adriano" });

    await colarDescricao("Java, Kafka e AWS.");

    expect(await screen.findByLabelText("Idioma do currículo")).toHaveValue("pt");
  });
});
