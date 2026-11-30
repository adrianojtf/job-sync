import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import type { ApiClient } from "../../api/api-client";
import { ApiClientProvider } from "../../api/ApiClientProvider";
import type { IdiomaDetectado } from "../../api/tipos";
import { ATRASO_EM_MS, MINIMO_DE_CARACTERES, useIdiomaDaVaga } from "./use-idioma-da-vaga";

const TEXTO_EM_INGLES = "We are hiring a backend engineer to build payment services. ".repeat(5);
const INGLES: IdiomaDetectado = { idioma: "en", confianca: 0.93, detectado: true };

function montar(detectar: (descricao: string) => Promise<IdiomaDetectado>) {
  const cliente = { detectarIdioma: vi.fn(detectar) } as unknown as ApiClient;
  const aoDetectar = vi.fn();
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ApiClientProvider cliente={cliente}>{children}</ApiClientProvider>
  );
  return { cliente, aoDetectar, wrapper };
}

async function passarOAtraso() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ATRASO_EM_MS + 10);
  });
}

describe("useIdiomaDaVaga", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("não consulta com menos caracteres que o mínimo", async () => {
    const { cliente, aoDetectar, wrapper } = montar(async () => INGLES);

    renderHook(() => useIdiomaDaVaga("a".repeat(MINIMO_DE_CARACTERES - 1), aoDetectar), {
      wrapper,
    });
    await passarOAtraso();

    expect(cliente.detectarIdioma).not.toHaveBeenCalled();
    expect(aoDetectar).not.toHaveBeenCalled();
  });

  it("consulta depois do atraso e avisa o idioma detectado", async () => {
    const { cliente, aoDetectar, wrapper } = montar(async () => INGLES);

    const { result } = renderHook(() => useIdiomaDaVaga(TEXTO_EM_INGLES, aoDetectar), { wrapper });
    expect(cliente.detectarIdioma).not.toHaveBeenCalled();
    await passarOAtraso();

    expect(cliente.detectarIdioma).toHaveBeenCalledTimes(1);
    expect(aoDetectar).toHaveBeenCalledWith("en");
    expect(result.current).toEqual(INGLES);
  });

  it("só consulta o último texto quando a digitação continua", async () => {
    const { cliente, aoDetectar, wrapper } = montar(async () => INGLES);
    const { rerender } = renderHook(({ texto }) => useIdiomaDaVaga(texto, aoDetectar), {
      wrapper,
      initialProps: { texto: TEXTO_EM_INGLES },
    });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(ATRASO_EM_MS - 100);
    });
    rerender({ texto: `${TEXTO_EM_INGLES} More text.` });
    await passarOAtraso();

    expect(cliente.detectarIdioma).toHaveBeenCalledTimes(1);
    expect(cliente.detectarIdioma).toHaveBeenCalledWith(expect.stringContaining("More text."));
  });

  it("não avisa quando a detecção caiu no idioma padrão", async () => {
    const { aoDetectar, wrapper } = montar(async () => ({
      idioma: "pt",
      confianca: 0.3,
      detectado: false,
    }));

    renderHook(() => useIdiomaDaVaga(TEXTO_EM_INGLES, aoDetectar), { wrapper });
    await passarOAtraso();

    expect(aoDetectar).not.toHaveBeenCalled();
  });

  it("reaproveita o resultado do mesmo texto sem consultar de novo", async () => {
    const { cliente, aoDetectar, wrapper } = montar(async () => INGLES);
    const { rerender } = renderHook(({ texto }) => useIdiomaDaVaga(texto, aoDetectar), {
      wrapper,
      initialProps: { texto: TEXTO_EM_INGLES },
    });
    await passarOAtraso();

    rerender({ texto: "curto" });
    rerender({ texto: TEXTO_EM_INGLES });
    await passarOAtraso();

    expect(cliente.detectarIdioma).toHaveBeenCalledTimes(1);
    expect(aoDetectar).toHaveBeenCalledTimes(2);
  });

  it("falha em silêncio quando a consulta é rejeitada", async () => {
    const { aoDetectar, wrapper } = montar(async () => {
      throw new Error("falha de rede");
    });

    const { result } = renderHook(() => useIdiomaDaVaga(TEXTO_EM_INGLES, aoDetectar), { wrapper });
    await passarOAtraso();

    expect(aoDetectar).not.toHaveBeenCalled();
    expect(result.current).toBeNull();
  });
});
