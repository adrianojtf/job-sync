import { expect, test } from "@playwright/test";
import { entrar, novoPerfil, semearPerfilCompleto } from "./apoio";

test("pergunta pelos produtos, grava só depois do clique e guarda a resposta no perfil", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-completude");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();

  await page.getByText(/pontos? para conferir antes de gerar o PDF/).click();
  const campo = page.getByRole("textbox", { name: /Quais produtos ou sistemas você atendeu/ });
  await expect(campo).toBeVisible();
  await campo.fill("Portal do Cliente, App Beta");
  const antes = await request.get(`/v1/perfil-estruturado/${perfil}`);
  expect((await antes.json()).experiencias[0].produtos).toEqual([]);

  await page.getByRole("button", { name: "Gravar no perfil" }).click();

  await expect(page.getByText(/Gravado no perfil/)).toBeVisible();
  const depois = await request.get(`/v1/perfil-estruturado/${perfil}`);
  expect((await depois.json()).experiencias[0].produtos).toEqual(["Portal do Cliente", "App Beta"]);
});
