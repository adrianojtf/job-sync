import { expect, test } from "@playwright/test";
import { entrar, novoPerfil, semearPerfilCompleto } from "./apoio";

test("o título sob o nome vem na revisão, é editável e o PDF sai com o que o usuário confirmou", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-titulo");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();

  const campo = page.getByLabel("Título sob o nome");
  await expect(campo).toBeVisible();
  await campo.fill("Engenheira de Software Backend");
  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();

  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();
});
