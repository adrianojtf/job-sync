import { expect, test, type Page } from "@playwright/test";
import { entrar, novoPerfil, semearPerfilCompleto } from "./apoio";

const PENDENCIA = {
  secao: "Vaga",
  mensagem: "A vaga exige Kafka e o seu perfil não traz evidência.",
  acao: "Se você tem essa experiência, inclua-a no perfil.",
};

type Severidade = "CRITICA" | "ATENCAO";

async function abrirRevisaoComPendencia(
  page: Page,
  request: Parameters<typeof semearPerfilCompleto>[0],
  severidade: Severidade,
) {
  const perfil = novoPerfil("e2e-pendencias");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.route("**/v1/curriculos/*/rascunhos-adaptados", async (rota) => {
    const resposta = await rota.fetch();
    const corpo = await resposta.json();
    corpo.rascunho.pendencias = [
      {
        ...PENDENCIA,
        codigo: severidade === "CRITICA" ? "OBRIGATORIO_SEM_EVIDENCIA" : "METRICA_FRACA",
        severidade,
      },
    ];
    await rota.fulfill({ response: resposta, json: corpo });
  });
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
}

test("com pendência crítica, lista o problema e só gera o PDF pelo gerar mesmo assim", async ({
  page,
  request,
}) => {
  await abrirRevisaoComPendencia(page, request, "CRITICA");

  await page.getByText(/pontos? para conferir antes de gerar o PDF/).click();
  await expect(page.getByText("Crítica:")).toBeVisible();
  await expect(page.getByText(PENDENCIA.mensagem)).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirmar e gerar PDF" })).toHaveCount(0);

  await page.getByRole("button", { name: "Gerar mesmo assim (1 crítica pendente)" }).click();

  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();
});

test("pendência de atenção nunca bloqueia o PDF", async ({ page, request }) => {
  await abrirRevisaoComPendencia(page, request, "ATENCAO");

  await page.getByText(/pontos? para conferir antes de gerar o PDF/).click();
  await expect(page.getByText("Atenção:")).toBeVisible();

  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();

  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();
});
