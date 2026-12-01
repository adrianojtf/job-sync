import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import {
  abrirDadosPessoais,
  avisoDeStatus,
  entrar,
  EXPERIENCIAS_COM_REACT,
  novoPerfil,
  PDF_MINIMO,
  SAUDACAO,
  semearPerfilCompleto,
  expandirExperiencias,
} from "./apoio";

test("primeiro acesso: entrar, ver a Visão geral vazia e salvar o currículo mestre", async ({
  page,
}) => {
  const perfil = novoPerfil("e2e-perfil");

  await entrar(page, perfil);

  await expect(page.getByRole("heading", { level: 1 })).toHaveText(SAUDACAO);
  await expect(page.getByRole("heading", { name: "Complete seu currículo mestre" })).toBeVisible();
  await expect(page.getByRole("group", { name: "Vagas salvas" })).toContainText("0");

  await page.getByRole("link", { name: "Preencher meu perfil" }).click();
  await page.getByLabel("Nome completo").fill("Ana Lima");
  await page.getByLabel("E-mail").fill("ana@jobsync.test");
  await page.getByRole("button", { name: "Adicionar experiência" }).click();
  const experiencia = page.getByRole("group", { name: "Experiência 1" });
  await experiencia.getByLabel("Empresa").fill("Neoway");
  await experiencia.getByLabel("Cargo").fill("Desenvolvedora Python");
  await page.getByLabel("Nova tecnologia").fill("Python");
  await page.getByLabel("Nova tecnologia").press("Enter");
  await page.getByLabel("Nova tecnologia").fill("FastAPI");
  await page.getByLabel("Nova tecnologia").press("Enter");
  await page.getByRole("button", { name: "Salvar perfil" }).click();
  await expect(avisoDeStatus(page)).toHaveText("Perfil salvo.");

  await page.reload();
  await expect(page.getByLabel("Nome completo")).toHaveValue("Ana Lima");
  await expect(page.getByText("Python", { exact: true })).toBeVisible();
  await expect(page.getByText("FastAPI", { exact: true })).toBeVisible();
  await expect(page.getByRole("group", { name: "Experiência 1", exact: true })).toContainText(
    "Neoway",
  );

  await page.getByRole("link", { name: /Visão geral/ }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/, Ana$/);
  await expect(page.getByRole("heading", { name: "Complete seu currículo mestre" })).toBeHidden();
  await expect(
    page.getByRole("progressbar", { name: "Completude do currículo mestre" }),
  ).toHaveAttribute("aria-valuenow", "43");
});

test("ajustar para uma vaga, revisar, baixar o PDF, criar a candidatura e mover no Kanban", async ({
  page,
}) => {
  const perfil = novoPerfil("e2e-fluxo");
  await entrar(page, perfil);

  await page.getByRole("link", { name: /Meu perfil/ }).click();
  await page.getByLabel("Nome completo").fill("Bruno Costa");
  await page.getByLabel("E-mail").fill("bruno@jobsync.test");
  await page.getByRole("button", { name: "Adicionar experiência" }).click();
  const experiencia = page.getByRole("group", { name: "Experiência 1" });
  await experiencia.getByLabel("Empresa").fill("Olist");
  await experiencia.getByLabel("Cargo").fill("Backend");
  await experiencia.getByLabel("Principais responsabilidades").fill("APIs em Python e FastAPI.");
  await page.getByRole("button", { name: "Salvar perfil" }).click();
  await expect(avisoDeStatus(page)).toHaveText("Perfil salvo.");

  await page.getByRole("link", { name: /Meus currículos/ }).click();
  await page.getByRole("button", { name: "Enviar currículo" }).click();
  const envio = page.getByRole("dialog", { name: "Enviar currículo" });
  await envio.getByLabel("Nome de referência").fill("CV Backend");
  await envio.getByLabel("Arquivo PDF").setInputFiles(PDF_MINIMO);
  await envio.getByRole("button", { name: "Enviar" }).click();
  await expect(page.getByText("CV Backend")).toBeVisible();

  await page.getByRole("link", { name: /Vagas salvas/ }).click();
  await page.getByRole("button", { name: "Colar vaga" }).click();
  const colar = page.getByRole("dialog", { name: "Colar vaga" });
  await colar
    .getByLabel("Descrição da vaga")
    .fill("Senior Python Engineer\nPython, FastAPI e Kafka.");
  await colar.getByRole("button", { name: "Salvar vaga" }).click();
  await page.getByRole("button", { name: "Detalhes da vaga Senior Python Engineer" }).click();
  await page.getByRole("button", { name: "Ajustar currículo" }).click();

  await expect(
    page.getByRole("heading", { level: 1, name: "Ajustar para uma vaga" }),
  ).toBeVisible();
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByRole("button", { name: "Analisar vaga" }).click();
  await expect(page.getByRole("meter", { name: "Relevância" })).toHaveAttribute(
    "aria-valuenow",
    "85",
  );
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeHidden();
  const revisada = page.getByRole("group", { name: "Experiência 1" });
  await expect(page.getByText(/A IA pode ter estimado métricas e volumes/)).toBeVisible();
  await expect(revisada.getByLabel("Principais responsabilidades")).toHaveValue(
    "APIs em Python e FastAPI.",
  );
  await expect(revisada.getByLabel("Contexto")).toHaveValue("Contexto de Olist.");
  await revisada.getByLabel("Principais realizações").fill("APIs em Python, FastAPI e Kafka.");
  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Baixar PDF" }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(
    /^BrunoCosta-\d{4}-\d{2}-\d{2}-SeniorPythonEngineer-Globex\.pdf$/,
  );
  const conteudo = await readFile((await download.path())!);
  expect(conteudo.subarray(0, 5).toString()).toBe("%PDF-");
  await page.getByRole("button", { name: "Analisar aderência ATS" }).click();
  await expect(page.getByRole("region", { name: "Aderência ATS" })).toContainText("Kafka");

  await page.getByRole("link", { name: /Vagas salvas/ }).click();
  await page.getByRole("button", { name: "Criar candidatura para Senior Python Engineer" }).click();
  const candidatura = page.getByRole("dialog", { name: "Criar candidatura" });
  await candidatura.getByLabel("Empresa").fill("Globex");
  await candidatura.getByRole("button", { name: "Criar candidatura" }).click();
  await expect(page.getByText("Nenhuma vaga salva")).toBeVisible();

  await page.getByRole("link", { name: /Candidaturas/ }).click();
  await page.getByRole("button", { name: "Senior Python Engineer", exact: true }).click();
  await page
    .getByRole("dialog", { name: "Senior Python Engineer" })
    .getByLabel("Mover para")
    .selectOption("ENTREVISTA");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("region", { name: "Entrevista, 1 candidatura" })).toContainText(
    "Senior Python Engineer",
  );
  await page.reload();
  await expect(page.getByRole("region", { name: "Entrevista, 1 candidatura" })).toContainText(
    "Senior Python Engineer",
  );
});

test("confirmar candidatura na tela de ajuste: Aplicado no board, PDF no detalhe e vaga fora de Vagas salvas", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-confirmar");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Staff Platform Engineer");
  await page.getByLabel("Empresa").fill("Initech");
  await page
    .getByLabel("Descrição da vaga")
    .fill("Staff Platform Engineer\nGo, Kubernetes e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  await expect(page.getByRole("button", { name: "Confirmar candidatura" })).toBeHidden();
  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();
  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();

  await page.getByRole("button", { name: "Confirmar candidatura" }).click();

  const confirmacao = page.getByText("Candidatura confirmada em Aplicado.");
  await expect(confirmacao).toBeFocused();
  await expect(page.getByRole("button", { name: "Candidatura confirmada" })).toBeDisabled();

  await page.getByRole("link", { name: "Ver no board" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Candidaturas" })).toBeVisible();
  const aplicado = page.getByRole("region", { name: /^Aplicado/ });
  await expect(aplicado).toContainText("Staff Platform Engineer");
  await expect(aplicado).toContainText("Initech");

  await page.getByRole("button", { name: "Staff Platform Engineer", exact: true }).click();
  const detalhe = page.getByRole("dialog", { name: "Staff Platform Engineer" });
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    detalhe.getByRole("button", { name: "Baixar PDF do currículo usado" }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/-StaffPlatformEngineer-Initech\.pdf$/);
  const conteudo = await readFile((await download.path())!);
  expect(conteudo.subarray(0, 5).toString()).toBe("%PDF-");
  await page.keyboard.press("Escape");

  await page.getByRole("link", { name: /Vagas salvas/ }).click();
  await expect(
    page.getByRole("button", { name: "Detalhes da vaga Platform Engineer", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Detalhes da vaga Staff Platform Engineer", exact: true }),
  ).toHaveCount(0);

  await page.getByRole("link", { name: /Meus currículos/ }).click();
  await expect(
    page
      .getByRole("region", { name: "Biblioteca" })
      .getByText(/-StaffPlatformEngineer-Initech\.pdf/),
  ).toBeVisible();

  await page.getByRole("link", { name: /Candidaturas/ }).click();
  await page.reload();
  await expect(page.getByRole("region", { name: /^Aplicado/ })).toContainText(
    "Staff Platform Engineer",
  );
});

test("revisão do currículo adaptado: pede, aplica uma sugestão de IA e gera o PDF", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-sugestao-revisao");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Python, FastAPI e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);

  const experiencia = page.getByRole("group", { name: "Experiência 1" });
  await experiencia.getByLabel("Principais realizações").fill("APIs em Python e Kafka.");
  await page.getByRole("button", { name: "Sugestões de IA para experiência 1" }).click();
  const sugestao = page.getByRole("region", { name: "Sugestão da IA para experiência 1" });
  await expect(sugestao).toContainText("- Sugestão com vaga: APIs em Python e Kafka.");
  await expect(sugestao).toContainText("Contexto: Sugestão com vaga: Contexto de Olist.");
  await expect(experiencia.getByLabel("Principais realizações")).toHaveValue(
    "APIs em Python e Kafka.",
  );
  await page.getByRole("button", { name: "Aplicar sugestão em experiência 1" }).click();
  await expect(experiencia.getByLabel("Principais realizações")).toHaveValue(
    "Sugestão com vaga: APIs em Python e Kafka.",
  );
  await expect(experiencia.getByLabel("Contexto")).toHaveValue(
    "Sugestão com vaga: Contexto de Olist.",
  );
  await expect(experiencia.getByLabel("Principais realizações")).toBeFocused();

  const [download] = await Promise.all([
    page.waitForEvent("download"),
    (async () => {
      await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();
      await page.getByRole("button", { name: "Baixar PDF" }).click();
    })(),
  ]);
  expect(download.suggestedFilename()).toMatch(/-SeniorPythonEngineer-Globex\.pdf$/);
});

test("Meu perfil: sugestão de IA sem vaga altera o campo, mas não salva o perfil", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-sugestao-perfil");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/perfil");
  await abrirDadosPessoais(page);

  await page.getByRole("button", { name: "Sugestões de IA para resumo" }).click();
  await expect(page.getByRole("region", { name: "Sugestão da IA para resumo" })).toContainText(
    "Sugestão de escrita: Backend Python.",
  );
  await page.getByRole("button", { name: "Aplicar sugestão em resumo" }).click();
  await expect(page.getByLabel("Resumo profissional")).toHaveValue(
    "Sugestão de escrita: Backend Python.",
  );
  await expect(page.getByText("Alterações não salvas")).toBeVisible();

  await page.reload();
  await expect(page.getByLabel("Resumo profissional")).toHaveValue("Backend Python.");
});

test("revisão mostra a troca de tecnologia equivalente pedida pela vaga só na experiência mais recente", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-ajustes-tecnologia");
  await semearPerfilCompleto(request, perfil, EXPERIENCIAS_COM_REACT);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Desenvolvedor Angular");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Java e Angular.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);

  const ajustes = page.getByRole("list", { name: "Ajustes de tecnologia" });
  await expect(ajustes.getByRole("listitem")).toHaveCount(1);
  await expect(ajustes).toContainText("React → Angular em Front-end — Acme");
  await expect(
    page.getByRole("group", { name: "Experiência 1" }).getByLabel("Contexto"),
  ).toHaveValue("Contexto de Acme. Com Angular.");
  await expect(
    page.getByRole("group", { name: "Experiência 2" }).getByLabel("Contexto"),
  ).toHaveValue("Contexto de Initech.");
  await expect(page.getByText(/defender em entrevista/)).toBeVisible();
});

test("pedidos seguidos de sugestão na revisão mudam o foco da IA", async ({ page, request }) => {
  const perfil = novoPerfil("e2e-refino");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);
  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Senior Python Engineer");
  await page.getByLabel("Empresa").fill("Globex");
  await page.getByLabel("Descrição da vaga").fill("Python, FastAPI e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  const sugestao = page.getByRole("region", { name: "Sugestão da IA para resumo" });

  await page.getByRole("button", { name: "Sugestões de IA para resumo" }).click();
  await expect(sugestao).toContainText("Foco: aderência à vaga");
  await page.getByRole("button", { name: "Descartar sugestão de resumo" }).click();
  await page.getByRole("button", { name: "Sugestões de IA para resumo" }).click();

  await expect(sugestao).toContainText("Foco: impacto e resultados");
});

test("competências em tags e currículo adaptado: editar na revisão, reabrir depois, atualizar o PDF da candidatura e usar como base", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-adaptado");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);

  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Staff Platform Engineer");
  await page.getByLabel("Empresa").fill("Initech");
  await page
    .getByLabel("Descrição da vaga")
    .fill("Staff Platform Engineer\nGo, Kubernetes e Kafka.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);

  const tecnologias = page.getByRole("group", { name: "Tecnologias", exact: true });
  await expect(tecnologias.getByText("Python")).toBeVisible();
  await expect(tecnologias.getByText("FastAPI")).toBeVisible();
  await tecnologias.getByRole("button", { name: "Remover FastAPI" }).click();
  await tecnologias.getByLabel("Nova tag").fill("Kafka");
  await tecnologias.getByLabel("Nova tag").press("Enter");
  await expect(tecnologias.getByText("Kafka")).toBeVisible();
  await expect(tecnologias.getByText("FastAPI")).toHaveCount(0);
  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();
  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();

  const [primeiro] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Baixar PDF" }).click(),
  ]);
  const pdfConfirmado = await readFile((await primeiro.path())!);
  expect(pdfConfirmado.subarray(0, 5).toString()).toBe("%PDF-");

  await page.getByRole("button", { name: "Confirmar candidatura" }).click();
  await expect(page.getByText("Candidatura confirmada em Aplicado.")).toBeVisible();

  await page.getByRole("button", { name: "Editar currículo" }).click();
  await expect(page.getByRole("heading", { name: "Edite o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  const emEdicao = page.getByRole("group", { name: "Tecnologias", exact: true });
  await expect(emEdicao.getByText("Kafka")).toBeVisible();
  await emEdicao.getByRole("button", { name: "Remover Python" }).click();
  await page.getByRole("button", { name: "Salvar alterações" }).click();
  const [editado] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Baixar PDF" }).click(),
  ]);
  const pdfEditado = await readFile((await editado.path())!);
  expect(pdfEditado.equals(pdfConfirmado)).toBe(false);

  await page.reload();
  await page.getByRole("link", { name: /Meus currículos/ }).click();
  const adaptados = page.getByRole("region", { name: "Currículos adaptados" });
  await expect(adaptados).toContainText("Staff Platform Engineer · Initech");
  await adaptados.getByRole("link", { name: /^Editar / }).click();
  await expect(page.getByRole("heading", { name: "Edite o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  const reaberto = page.getByRole("group", { name: "Tecnologias", exact: true });
  await expect(reaberto.getByText("Kafka")).toBeVisible();
  await expect(reaberto.getByText("Python")).toHaveCount(0);
  await expect(reaberto.getByText("FastAPI")).toHaveCount(0);

  await page.getByRole("link", { name: /Candidaturas/ }).click();
  await page.getByRole("button", { name: "Staff Platform Engineer", exact: true }).click();
  const detalhe = page.getByRole("dialog", { name: "Staff Platform Engineer" });
  await expect(detalhe.getByRole("link", { name: "Editar currículo" })).toBeVisible();
  const [daCandidatura] = await Promise.all([
    page.waitForEvent("download"),
    detalhe.getByRole("button", { name: "Baixar PDF do currículo usado" }).click(),
  ]);
  const pdfDaCandidatura = await readFile((await daCandidatura.path())!);
  expect(pdfDaCandidatura.equals(pdfEditado)).toBe(true);
  await page.keyboard.press("Escape");

  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Principal Engineer");
  await page.getByLabel("Empresa").fill("Hooli");
  await page.getByLabel("Descrição da vaga").fill("Principal Engineer\nKafka e Terraform.");
  const base = page.getByLabel("Currículo base");
  const valorDaBase = await base
    .locator("option", { hasText: /^Adaptado: .*StaffPlatformEngineer/ })
    .getAttribute("value");
  await base.selectOption(valorDaBase!);
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  const daBase = page.getByRole("group", { name: "Tecnologias", exact: true });
  await expect(daBase.getByText("Kafka")).toBeVisible();
  await expect(daBase.getByText("Python")).toHaveCount(0);
  await daBase.getByLabel("Nova tag").fill("Terraform");
  await daBase.getByLabel("Nova tag").press("Enter");
  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();
  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();

  await page.getByRole("link", { name: /Meus currículos/ }).click();
  const doisAdaptados = page.getByRole("region", { name: "Currículos adaptados" });
  await expect(doisAdaptados.getByRole("link", { name: /^Editar / })).toHaveCount(2);
  await doisAdaptados.getByRole("link", { name: /^Editar .*StaffPlatformEngineer/ }).click();
  const original = page.getByRole("group", { name: "Tecnologias", exact: true });
  await expect(original.getByText("Kafka")).toBeVisible();
  await expect(original.getByText("Terraform")).toHaveCount(0);
});

test("competências por evidência: a tecnologia da vaga sem evidência fica de fora e aparece como lacuna", async ({
  page,
  request,
}) => {
  const perfil = novoPerfil("e2e-lacunas");
  await semearPerfilCompleto(request, perfil);
  await entrar(page, perfil);

  await page.goto("/ajustar-vaga");
  await page.getByLabel("Título da vaga").fill("Staff Platform Engineer");
  await page.getByLabel("Empresa").fill("Initech");
  await page
    .getByLabel("Descrição da vaga")
    .fill("Staff Platform Engineer\nPython, FastAPI, Kafka e Docker.");
  await page.getByRole("button", { name: "Gerar currículo adaptado" }).click();
  await expect(page.getByRole("heading", { name: "Revise o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);

  const competencias = page.getByRole("region", { name: "Competências", exact: true });
  await expect(competencias.getByText("Python")).toBeVisible();
  await expect(competencias.getByText("FastAPI")).toBeVisible();
  await expect(competencias.getByText("Kafka")).toHaveCount(0);
  await expect(competencias.getByText("Docker")).toHaveCount(0);

  const lacunas = page.getByRole("region", { name: "Tecnologias da vaga fora das competências" });
  await expect(lacunas).toContainText("Kafka, Docker");

  const categoria = competencias.getByRole("group").first();
  await categoria.getByLabel("Nova tag").fill("Kafka");
  await categoria.getByLabel("Nova tag").press("Enter");
  await expect(lacunas).toContainText("Docker");
  await expect(lacunas).not.toContainText("Kafka");

  await categoria.getByLabel("Nova tag").fill("Docker");
  await categoria.getByLabel("Nova tag").press("Enter");
  await expect(lacunas).toHaveCount(0);

  await page.getByRole("button", { name: "Confirmar e gerar PDF" }).click();
  await expect(page.getByRole("button", { name: "Baixar PDF" })).toBeVisible();
  await page.getByRole("button", { name: "Editar currículo" }).click();
  await expect(page.getByRole("heading", { name: "Edite o currículo adaptado" })).toBeVisible();
  await expandirExperiencias(page);
  await expect(
    page.getByRole("region", { name: "Tecnologias da vaga fora das competências" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("region", { name: "Competências", exact: true }).getByText("Docker"),
  ).toBeVisible();
});
