import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import type { ApiClient } from "../../api/api-client";
import { ApiClientProvider } from "../../api/ApiClientProvider";
import type { AnaliseAts, ContextoVaga, RascunhoCurriculoAdaptado } from "../../api/tipos";
import { ATRASO_EM_MS, useAtsDoRascunho } from "./use-ats-do-rascunho";

const contextoVaga: ContextoVaga = {
  descricao_vaga: "Vaga com Kafka.",
  idioma_alvo: "pt",
  analise_vaga: { requisitos: [], ambiguidade: [], texto_original: "Vaga com Kafka." },
};

const rascunho = (resumo: string): RascunhoCurriculoAdaptado => ({
  nome_completo: "Ana Souza",
  secoes: [{ tipo: "PERFIL", titulo: "Perfil", conteudo: resumo }],
  experiencias: null,
});

const analise = (nota: number | null): AnaliseAts => ({
  nome_completo: "Ana Souza",
  nota,
  requisitos_faltantes: [],
  sugestoes: [],
  achados: [],
});

function montar(respostas: (() => Promise<AnaliseAts>)[]) {
  const analisarAts = vi.fn();
  respostas.forEach((resposta) => analisarAts.mockImplementationOnce(resposta));
  const cliente = { analisarAts } as unknown as ApiClient;
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ApiClientProvider cliente={cliente}>{children}</ApiClientProvider>
  );
  return { analisarAts, wrapper };
}

const resolvida = (nota: number | null) => () => Promise.resolve(analise(nota));

async function passar(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

describe("useAtsDoRascunho", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("analisa o rascunho em edição ao abrir, sem esperar o atraso", async () => {
    const { analisarAts, wrapper } = montar([resolvida(62)]);

    const { result } = renderHook(
      () =>
        useAtsDoRascunho({
          habilitado: true,
          obterRascunho: () => rascunho("Resumo."),
          contextoVaga,
        }),
      { wrapper },
    );
    await passar(10);

    expect(analisarAts).toHaveBeenCalledTimes(1);
    expect(analisarAts.mock.calls[0]?.[1]).toMatchObject({
      descricao_vaga: "Vaga com Kafka.",
      idioma_alvo: "pt",
      curriculo_em_edicao: rascunho("Resumo."),
    });
    expect(result.current.analise?.nota).toBe(62);
    expect(result.current.notaAnterior).toBeNull();
  });

  it("não chama a API quando está desabilitado", async () => {
    const { analisarAts, wrapper } = montar([resolvida(62)]);

    renderHook(
      () =>
        useAtsDoRascunho({ habilitado: false, obterRascunho: () => rascunho("x"), contextoVaga }),
      { wrapper },
    );
    await passar(ATRASO_EM_MS + 10);

    expect(analisarAts).not.toHaveBeenCalled();
  });

  it("reavalia depois do atraso e guarda a nota anterior", async () => {
    const { analisarAts, wrapper } = montar([resolvida(62), resolvida(71)]);
    const { result } = renderHook(
      () =>
        useAtsDoRascunho({ habilitado: true, obterRascunho: () => rascunho("x"), contextoVaga }),
      { wrapper },
    );
    await passar(10);

    act(() => result.current.reavaliar());
    expect(analisarAts).toHaveBeenCalledTimes(1);
    await passar(ATRASO_EM_MS + 10);

    expect(analisarAts).toHaveBeenCalledTimes(2);
    expect(result.current.analise?.nota).toBe(71);
    expect(result.current.notaAnterior).toBe(62);
  });

  it("junta pedidos seguidos em uma única reavaliação", async () => {
    const { analisarAts, wrapper } = montar([resolvida(62), resolvida(65)]);
    const { result } = renderHook(
      () =>
        useAtsDoRascunho({ habilitado: true, obterRascunho: () => rascunho("x"), contextoVaga }),
      { wrapper },
    );
    await passar(10);

    act(() => result.current.reavaliar());
    await passar(ATRASO_EM_MS / 2);
    act(() => result.current.reavaliar());
    await passar(ATRASO_EM_MS + 10);

    expect(analisarAts).toHaveBeenCalledTimes(2);
  });

  it("mantém uma requisição em voo e refaz com o texto mais novo depois dela", async () => {
    let textoAtual = "v1";
    let liberarPrimeira: (valor: AnaliseAts) => void = () => undefined;
    const primeira = () => new Promise<AnaliseAts>((resolver) => (liberarPrimeira = resolver));
    const { analisarAts, wrapper } = montar([primeira, resolvida(80)]);
    const { result } = renderHook(
      () =>
        useAtsDoRascunho({
          habilitado: true,
          obterRascunho: () => rascunho(textoAtual),
          contextoVaga,
        }),
      { wrapper },
    );
    await passar(10);

    textoAtual = "v2";
    act(() => result.current.reavaliar());
    await passar(ATRASO_EM_MS + 10);
    expect(analisarAts).toHaveBeenCalledTimes(1);

    await act(async () => liberarPrimeira(analise(50)));
    await passar(10);

    expect(analisarAts).toHaveBeenCalledTimes(2);
    expect(analisarAts.mock.calls[1]?.[1].curriculo_em_edicao).toEqual(rascunho("v2"));
    expect(result.current.analise?.nota).toBe(80);
  });

  it("falha mantém a análise anterior e sinaliza o erro", async () => {
    const { wrapper } = montar([resolvida(62), () => Promise.reject(new Error("falhou"))]);
    const { result } = renderHook(
      () =>
        useAtsDoRascunho({ habilitado: true, obterRascunho: () => rascunho("x"), contextoVaga }),
      { wrapper },
    );
    await passar(10);

    act(() => result.current.reavaliar());
    await passar(ATRASO_EM_MS + 10);

    expect(result.current.erro).toBe(true);
    expect(result.current.analise?.nota).toBe(62);
    expect(result.current.carregando).toBe(false);
  });

  it("aoSairDoCampo só reavalia quando o texto mudou desde a última análise", async () => {
    let texto = "v1";
    const { analisarAts, wrapper } = montar([resolvida(62), resolvida(66)]);
    const { result } = renderHook(
      () =>
        useAtsDoRascunho({ habilitado: true, obterRascunho: () => rascunho(texto), contextoVaga }),
      { wrapper },
    );
    await passar(10);

    act(() => result.current.aoSairDoCampo());
    await passar(ATRASO_EM_MS + 10);
    expect(analisarAts).toHaveBeenCalledTimes(1);

    texto = "v2";
    act(() => result.current.aoSairDoCampo());
    await passar(ATRASO_EM_MS + 10);
    expect(analisarAts).toHaveBeenCalledTimes(2);
  });

  it("não atualiza o estado depois de desmontar", async () => {
    let liberar: (valor: AnaliseAts) => void = () => undefined;
    const { analisarAts, wrapper } = montar([() => new Promise<AnaliseAts>((r) => (liberar = r))]);
    const { unmount } = renderHook(
      () =>
        useAtsDoRascunho({ habilitado: true, obterRascunho: () => rascunho("x"), contextoVaga }),
      { wrapper },
    );
    await passar(10);
    unmount();

    await act(async () => liberar(analise(50)));

    expect(analisarAts).toHaveBeenCalledTimes(1);
  });
});
