import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import type { ApiClient } from "../../api/api-client";
import { ApiClientProvider } from "../../api/ApiClientProvider";
import type {
  AnaliseVaga,
  AuditoriaDoCurriculo,
  PendenciaDoCurriculo,
  RascunhoCurriculoAdaptado,
} from "../../api/tipos";
import { useAuditoriaDoRascunho } from "./use-auditoria-do-rascunho";

const analiseVaga: AnaliseVaga = { requisitos: [], ambiguidade: [], texto_original: "Vaga." };

const rascunho = (resumo: string): RascunhoCurriculoAdaptado => ({
  nome_completo: "Ana Souza",
  secoes: [{ tipo: "PERFIL", titulo: "Perfil", conteudo: resumo }],
  experiencias: [],
});

const pendencia = (severidade: "CRITICA" | "ATENCAO"): PendenciaDoCurriculo => ({
  codigo: "OBRIGATORIO_SEM_EVIDENCIA",
  severidade,
  secao: "Vaga",
  mensagem: "A vaga exige Kafka.",
  acao: "Inclua no perfil.",
});

const auditoria = (...pendencias: PendenciaDoCurriculo[]): AuditoriaDoCurriculo => ({
  pendencias,
  criticas: pendencias.filter((p) => p.severidade === "CRITICA").length,
  atencao: pendencias.filter((p) => p.severidade === "ATENCAO").length,
});

function montar(respostas: (() => Promise<AuditoriaDoCurriculo>)[]) {
  const auditarCurriculo = vi.fn();
  respostas.forEach((resposta) => auditarCurriculo.mockImplementationOnce(resposta));
  const cliente = { auditarCurriculo } as unknown as ApiClient;
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ApiClientProvider cliente={cliente}>{children}</ApiClientProvider>
  );
  return { auditarCurriculo, wrapper };
}

async function passar(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

function usar(wrapper: ({ children }: { children: ReactNode }) => ReactNode, habilitado = true) {
  let atual = "primeira";
  const resultado = renderHook(
    () =>
      useAuditoriaDoRascunho({
        habilitado,
        perfil: "ana",
        analiseVaga,
        pendenciasIniciais: [pendencia("CRITICA")],
        obterRascunho: () => rascunho(atual),
      }),
    { wrapper },
  );
  return { ...resultado, editar: (texto: string) => (atual = texto) };
}

describe("useAuditoriaDoRascunho", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("começa com as pendências da adaptação, sem chamar a API", () => {
    const { auditarCurriculo, wrapper } = montar([]);

    const { result } = usar(wrapper);

    expect(result.current.pendencias).toEqual([pendencia("CRITICA")]);
    expect(auditarCurriculo).not.toHaveBeenCalled();
  });

  it("reaudita depois da pausa na edição, com o rascunho mais novo", async () => {
    const { auditarCurriculo, wrapper } = montar([() => Promise.resolve(auditoria())]);
    const { result, editar } = usar(wrapper);

    editar("Segunda");
    act(() => result.current.registrarEdicao());
    await passar(100);
    expect(auditarCurriculo).not.toHaveBeenCalled();
    await passar(1000);

    expect(auditarCurriculo).toHaveBeenCalledTimes(1);
    expect(auditarCurriculo.mock.calls[0]?.[0]).toMatchObject({
      perfil_identificador: "ana",
      analise_vaga: analiseVaga,
      curriculo_em_edicao: rascunho("Segunda"),
    });
    expect(result.current.pendencias).toEqual([]);
  });

  it("junta várias edições seguidas em uma só auditoria", async () => {
    const { auditarCurriculo, wrapper } = montar([() => Promise.resolve(auditoria())]);
    const { result } = usar(wrapper);

    act(() => result.current.registrarEdicao());
    await passar(300);
    act(() => result.current.registrarEdicao());
    await passar(300);
    act(() => result.current.registrarEdicao());
    await passar(1500);

    expect(auditarCurriculo).toHaveBeenCalledTimes(1);
  });

  it("mantém a última lista quando a auditoria falha", async () => {
    const { wrapper } = montar([() => Promise.reject(new Error("falhou"))]);
    const { result } = usar(wrapper);

    act(() => result.current.registrarEdicao());
    await passar(1500);

    expect(result.current.pendencias).toEqual([pendencia("CRITICA")]);
  });

  it("não audita quando está desabilitada", async () => {
    const { auditarCurriculo, wrapper } = montar([]);
    const { result } = usar(wrapper, false);

    act(() => result.current.registrarEdicao());
    await passar(1500);

    expect(auditarCurriculo).not.toHaveBeenCalled();
  });
});
