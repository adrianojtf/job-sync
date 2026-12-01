import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import {
  entrar,
  expandirExperiencias,
  novoPerfil,
  semearPerfilCompleto,
  violacoesGraves,
} from "./apoio";

/** Dá ao perfil semeado uma responsabilidade na experiência, onde a skill pode ser encaixada. */
async function semearComResponsabilidade(request: APIRequestContext, perfil: string) {
  await semearPerfilCompleto(request, perfil);
  const atual = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  atual.experiencias[0].responsabilidades = ["Manter APIs de pagamento."];
  const resposta = await request.put(`/v1/perfil-estruturado/${perfil}`, { data: atual });
  expect(resposta.ok()).toBeTruthy();
}

async function abrirEdicao(page: Page, perfil: string) {
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython, Kafka e AWS.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("region", { name: "Aderência ao ATS" })).toContainText("Kafka");
  await expandirExperiencias(page);
}

test("adição rápida: marca a experiência, vê o antes e o depois, aceita e grava no perfil", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-skill-rapida");
  await semearComResponsabilidade(request, perfil);
  await abrirEdicao(page, perfil);

  await page.getByRole("button", { name: "Adicionar Kafka ao currículo" }).click();
  const dialogo = page.getByRole("dialog", { name: "Adicionar Kafka ao currículo" });
  await expect(dialogo.getByRole("checkbox", { name: /Backend - Olist/ })).toBeChecked();
  await dialogo.getByRole("button", { name: "Ver propostas" }).click();
  await expect(dialogo.getByText("Manter APIs de pagamento.", { exact: true })).toBeVisible();
  await expect(dialogo.getByText("Manter APIs de pagamento usando Kafka.")).toBeVisible();
  await dialogo.getByRole("checkbox", { name: /aceitar a reescrita/i }).check();
  await dialogo.getByRole("button", { name: "Aplicar" }).click();
  await expect(dialogo.getByText(/Kafka adicionada ao currículo/)).toBeVisible();
  await dialogo.getByRole("button", { name: "Concluir" }).click();

  const experiencia = page.getByRole("group", { name: "Experiência 1" });
  await expect(experiencia.getByLabel("Principais responsabilidades")).toHaveValue(
    "Manter APIs de pagamento usando Kafka.",
  );
  await expect(
    page.getByRole("group", { name: "Skills da experiência 1" }).getByText("Kafka"),
  ).toBeVisible();

  const salvo = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  expect(salvo.experiencias[0].responsabilidades).toEqual([
    "Manter APIs de pagamento usando Kafka.",
  ]);
  expect(salvo.experiencias[0].skills).toContain("Kafka");
  expect(salvo.tecnologias).toContain("Kafka");
});

test("lacuna real: nada vem marcado e a confirmação é obrigatória; recusar a reescrita adiciona só a skill", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-skill-lacuna");
  await semearComResponsabilidade(request, perfil);
  await abrirEdicao(page, perfil);

  await page.getByRole("button", { name: "Adicionar AWS ao currículo" }).click();
  const dialogo = page.getByRole("dialog", { name: "Adicionar AWS ao currículo" });
  const experiencia = dialogo.getByRole("checkbox", { name: /Backend - Olist/ });
  await expect(experiencia).not.toBeChecked();
  await experiencia.check();
  const continuar = dialogo.getByRole("button", { name: "Ver propostas" });
  await expect(continuar).toBeDisabled();

  await dialogo.getByRole("checkbox", { name: /confirmo que usei AWS/i }).check();
  await expect(continuar).toBeEnabled();
  await continuar.click();
  await expect(dialogo.getByText("Manter APIs de pagamento usando AWS.")).toBeVisible();
  await dialogo.getByRole("button", { name: "Aplicar" }).click();
  await dialogo.getByRole("button", { name: "Concluir" }).click();

  await expect(
    page.getByRole("group", { name: "Experiência 1" }).getByLabel("Principais responsabilidades"),
  ).toHaveValue("Manter APIs de pagamento.");
  await expect(
    page.getByRole("group", { name: "Skills da experiência 1" }).getByText("AWS"),
  ).toBeVisible();
  const salvo = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  expect(salvo.experiencias[0].responsabilidades).toEqual(["Manter APIs de pagamento."]);
  expect(salvo.experiencias[0].skills).toContain("AWS");
});

test("o modal da adição rápida não tem violações graves e devolve o foco ao +", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-skill-a11y");
  await semearComResponsabilidade(request, perfil);
  await abrirEdicao(page, perfil);

  const botao = page.getByRole("button", { name: "Adicionar Kafka ao currículo" });
  await botao.focus();
  await page.keyboard.press("Enter");
  const dialogo = page.getByRole("dialog", { name: "Adicionar Kafka ao currículo" });
  await expect(dialogo).toBeVisible();
  expect(await violacoesGraves(page)).toEqual([]);

  await dialogo.getByRole("button", { name: "Ver propostas" }).click();
  await expect(dialogo.getByText("Manter APIs de pagamento usando Kafka.")).toBeVisible();
  expect(await violacoesGraves(page)).toEqual([]);

  await page.keyboard.press("Escape");
  await expect(dialogo).toBeHidden();
  await expect(botao).toBeFocused();
});

test("adição rápida de responsabilidade: edita o texto, adiciona na experiência e grava no perfil", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-resp-rapida");
  await semearComResponsabilidade(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Senior Python Engineer\nPython e Docker.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("region", { name: "Aderência ao ATS" })).toContainText("Docker");
  await expandirExperiencias(page);

  await page.getByRole("button", { name: "Adicionar Docker ao currículo" }).click();
  const dialogo = page.getByRole("dialog", { name: "Adicionar Docker ao currículo" });
  await expect(dialogo.getByRole("checkbox", { name: /Backend - Olist/ })).toBeChecked();
  await dialogo
    .getByLabel("Texto da responsabilidade")
    .fill("Empacotei os serviços de pagamento com Docker.");
  await dialogo.getByRole("button", { name: "Aplicar" }).click();
  await expect(dialogo.getByText(/Responsabilidade adicionada ao currículo/)).toBeVisible();
  await dialogo.getByRole("button", { name: "Concluir" }).click();

  await expect(
    page.getByRole("group", { name: "Experiência 1" }).getByLabel("Principais responsabilidades"),
  ).toHaveValue("Manter APIs de pagamento.\nEmpacotei os serviços de pagamento com Docker.");
  await expect(page.getByText(/depois desta avaliação/i)).toBeVisible();

  const salvo = await (await request.get(`/v1/perfil-estruturado/${perfil}`)).json();
  expect(salvo.experiencias[0].responsabilidades).toEqual([
    "Manter APIs de pagamento.",
    "Empacotei os serviços de pagamento com Docker.",
  ]);
});
