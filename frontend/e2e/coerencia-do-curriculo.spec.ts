import { expect, test, type Page } from "@playwright/test";
import { entrar, novoPerfil, semearPerfilCompleto, violacoesGraves } from "./apoio";

async function abrirRevisao(page: Page, request: Parameters<typeof semearPerfilCompleto>[0]) {
  const perfil = novoPerfil("e2e-coerencia");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  return page.getByRole("region", { name: "Coerência do currículo" });
}

test("avalia a coerência, marca a seção editada como desatualizada e reavalia sem bloquear o PDF", async ({
  page,
  request,
}) => {
  const painel = await abrirRevisao(page, request);
  await expect(painel).toContainText(/sem verificação factual externa/i);

  await painel.getByRole("button", { name: "Avaliar" }).click();

  await expect(painel.getByRole("button", { name: "Reavaliar" })).toBeVisible();
  await expect(painel).toContainText("Resumo");
  await expect(painel).toContainText(/Alta/);
  await expect(painel).not.toContainText(/Revisar esta seção/);

  const resumo = page.getByLabel("Resumo profissional");
  await resumo.fill("Resumo INVENTADO com números que não existem.");
  await expect(painel).toContainText(/avaliação desatualizada/i);

  await painel.getByRole("button", { name: "Reavaliar" }).click();

  await expect(painel).toContainText(/Revisar esta seção/);
  await expect(painel).toContainText(/Baixa/);
  await expect(painel).not.toContainText(/avaliação desatualizada/i);
  await expect(painel).toContainText(/Antes: \d+/);
  await expect(page.getByRole("button", { name: "Confirmar e gerar PDF" })).toBeEnabled();
});

test("clicar na seção do painel leva o foco ao campo dela", async ({ page, request }) => {
  const painel = await abrirRevisao(page, request);
  await painel.getByRole("button", { name: "Avaliar" }).click();
  await expect(painel.getByRole("button", { name: "Reavaliar" })).toBeVisible();

  await painel.getByRole("button", { name: "Resumo", exact: true }).click();

  await expect(page.getByLabel("Resumo profissional")).toBeFocused();
});

test("com o serviço de avaliação indisponível, explica o problema e deixa continuar editando", async ({
  page,
  request,
}) => {
  const painel = await abrirRevisao(page, request);
  await page.route("**/v1/curriculos/avaliacoes-coerencia", (rota) =>
    rota.fulfill({
      status: 502,
      contentType: "application/problem+json",
      body: JSON.stringify({ title: "Avaliação de coerência indisponível", status: 502 }),
    }),
  );

  await painel.getByRole("button", { name: "Avaliar" }).click();

  await expect(painel.getByRole("alert")).toContainText(/indisponível/i);
  await page.getByLabel("Resumo profissional").fill("Pode continuar editando.");
  await expect(page.getByRole("button", { name: "Confirmar e gerar PDF" })).toBeEnabled();
});

test("o painel de coerência não tem violações graves de acessibilidade e o nível aparece em texto", async ({
  page,
  request,
}) => {
  const painel = await abrirRevisao(page, request);
  await painel.getByRole("button", { name: "Avaliar" }).click();
  await expect(painel.getByRole("button", { name: "Reavaliar" })).toBeVisible();

  expect(await violacoesGraves(page)).toEqual([]);
  await expect(painel.getByRole("listitem").first()).toContainText(/Alta|Média|Baixa/);
});
