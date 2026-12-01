import { expect, test } from "@playwright/test";
import {
  entrar,
  novoPerfil,
  semearPerfilCompleto,
  violacoesGraves,
  expandirExperiencias,
} from "./apoio";

test("edição guiada por ATS: abre direto, elucida uma experiência, grava no perfil e reavalia", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-guiada-ats");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page
    .getByLabel("Descrição da vaga")
    .fill("Senior Python Engineer\nPython, FastAPI e Kafka.");

  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();

  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();

  await expandirExperiencias(page);
  await expect(page.getByText(/perguntas sobre a vaga/i)).toHaveCount(0);
  const painel = page.getByRole("region", { name: "Aderência ao ATS" });
  await expect(painel).toContainText("O que o ATS apontou");
  await expect(painel).toContainText("Kafka");

  await page.getByRole("button", { name: "Elucidar e melhorar experiência 1" }).click();
  const dialogo = page.getByRole("dialog", { name: "Elucidar e melhorar" });
  await dialogo.getByRole("button", { name: "Gerar perguntas" }).click();
  await dialogo.getByLabel("Como você usou Kafka?").fill("Em eventos de pagamento.");
  await dialogo.getByRole("button", { name: "Redigir texto" }).click();
  await expect(dialogo.getByLabel("Texto do item 1")).toHaveValue(
    "Usei Kafka: Em eventos de pagamento.",
  );
  await dialogo.getByRole("button", { name: "Aplicar ao currículo" }).click();
  await expect(dialogo.getByText(/itens aplicados ao currículo/i)).toBeVisible();
  await dialogo.getByRole("button", { name: "Concluir" }).click();

  const experiencia = page.getByRole("group", { name: "Experiência 1" });
  await expect(experiencia.getByLabel("Principais responsabilidades")).toHaveValue(
    /Usei Kafka: Em eventos de pagamento\./,
  );
  await expect(painel).toBeVisible();

  const salvo = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  expect(salvo.experiencias[0].responsabilidades).toContain("Usei Kafka: Em eventos de pagamento.");
  expect(salvo.experiencias[0].skills).toContain("Kafka");
});

test("a edição guiada respeita a opção de não gravar no perfil", async ({ page, request }) => {
  const perfil = novoPerfil("e2e-guiada-ats-off");
  await semearPerfilCompleto(request, perfil);
  const atual = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  await request.put(`/v1/perfil-estruturado/${perfil}`, {
    data: { ...atual, gravar_elucidacoes_no_perfil: false },
  });
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("region", { name: "Aderência ao ATS" })).toContainText("Kafka");

  await page.getByRole("button", { name: "Elucidar e melhorar experiência 1" }).click();
  const dialogo = page.getByRole("dialog", { name: "Elucidar e melhorar" });
  await dialogo.getByRole("button", { name: "Gerar perguntas" }).click();
  await dialogo.getByLabel("Como você usou Kafka?").fill("Em eventos.");
  await dialogo.getByRole("button", { name: "Redigir texto" }).click();
  await dialogo.getByRole("button", { name: "Aplicar ao currículo" }).click();
  await dialogo.getByRole("button", { name: "Concluir" }).click();

  const salvo = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  expect(salvo.experiencias[0].skills).not.toContain("Kafka");
  await expect(
    page.getByRole("group", { name: "Experiência 1" }).getByLabel("Principais responsabilidades"),
  ).toHaveValue(/Usei Kafka: Em eventos\./);
});

test("a edição guiada e o diálogo de elucidação não têm violações graves e o foco fica no diálogo", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-guiada-ats-a11y");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("region", { name: "Aderência ao ATS" })).toContainText("Kafka");

  expect(await violacoesGraves(page)).toEqual([]);

  const abrir = page.getByRole("button", { name: "Elucidar e melhorar experiência 1" });
  await abrir.focus();
  await page.keyboard.press("Enter");
  const dialogo = page.getByRole("dialog", { name: "Elucidar e melhorar" });
  await expect(dialogo).toBeVisible();
  await expect(dialogo.locator(":focus")).toHaveCount(1);
  expect(await violacoesGraves(page)).toEqual([]);

  await page.keyboard.press("Escape");
  await expect(dialogo).toBeHidden();
  await expect(abrir).toBeFocused();
});
