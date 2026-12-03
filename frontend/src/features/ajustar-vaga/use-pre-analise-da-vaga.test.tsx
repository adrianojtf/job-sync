import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import type { ApiClient } from "../../api/api-client";
import { ApiClientProvider } from "../../api/ApiClientProvider";
import { ATRASO_EM_MS, MINIMO_DE_CARACTERES } from "./use-idioma-da-vaga";
import { usePreAnaliseDaVaga } from "./use-pre-analise-da-vaga";

const VAGA = "Procuramos pessoa engenheira de software backend com Python e FastAPI. ".repeat(5);

function montar(preAnalisar: (descricao: string) => Promise<void> = async () => {}) {
  const cliente = { preAnalisarVaga: vi.fn(preAnalisar) } as unknown as ApiClient;
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ApiClientProvider cliente={cliente}>{children}</ApiClientProvider>
  );
  return { cliente, wrapper };
}

async function passarOAtraso() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ATRASO_EM_MS + 10);
  });
}

describe("usePreAnaliseDaVaga", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("não pré-analisa com menos caracteres que o mínimo", async () => {
    const { cliente, wrapper } = montar();

    renderHook(() => usePreAnaliseDaVaga("a".repeat(MINIMO_DE_CARACTERES - 1)), { wrapper });
    await passarOAtraso();

    expect(cliente.preAnalisarVaga).not.toHaveBeenCalled();
  });

  it("pré-analisa a descrição, sem os espaços das pontas, depois do atraso", async () => {
    const { cliente, wrapper } = montar();

    renderHook(() => usePreAnaliseDaVaga(`  ${VAGA}\n`), { wrapper });
    expect(cliente.preAnalisarVaga).not.toHaveBeenCalled();
    await passarOAtraso();

    expect(cliente.preAnalisarVaga).toHaveBeenCalledTimes(1);
    expect(cliente.preAnalisarVaga).toHaveBeenCalledWith(VAGA.trim());
  });

  it("pré-analisa só o último texto quando a digitação continua", async () => {
    const { cliente, wrapper } = montar();
    const { rerender } = renderHook(({ texto }) => usePreAnaliseDaVaga(texto), {
      wrapper,
      initialProps: { texto: VAGA },
    });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(ATRASO_EM_MS - 100);
    });
    rerender({ texto: `${VAGA} Inglês avançado.` });
    await passarOAtraso();

    expect(cliente.preAnalisarVaga).toHaveBeenCalledTimes(1);
    expect(cliente.preAnalisarVaga).toHaveBeenCalledWith(`${VAGA} Inglês avançado.`.trim());
  });

  it("não repete a pré-análise da mesma descrição", async () => {
    const { cliente, wrapper } = montar();
    const { rerender } = renderHook(({ texto }) => usePreAnaliseDaVaga(texto), {
      wrapper,
      initialProps: { texto: VAGA },
    });
    await passarOAtraso();

    rerender({ texto: "curto" });
    rerender({ texto: `${VAGA} ` });
    await passarOAtraso();
    rerender({ texto: VAGA });
    await passarOAtraso();

    expect(cliente.preAnalisarVaga).toHaveBeenCalledTimes(1);
  });

  it("pré-analisa cada descrição diferente uma vez", async () => {
    const { cliente, wrapper } = montar();
    const outraVaga = `${VAGA} Vaga diferente.`;
    const { rerender } = renderHook(({ texto }) => usePreAnaliseDaVaga(texto), {
      wrapper,
      initialProps: { texto: VAGA },
    });
    await passarOAtraso();

    rerender({ texto: outraVaga });
    await passarOAtraso();

    expect(cliente.preAnalisarVaga).toHaveBeenCalledTimes(2);
    expect(cliente.preAnalisarVaga).toHaveBeenLastCalledWith(outraVaga.trim());
  });

  it("ignora a falha da pré-análise e não tenta de novo", async () => {
    const { cliente, wrapper } = montar(async () => {
      throw new Error("429");
    });
    const { rerender } = renderHook(({ texto }) => usePreAnaliseDaVaga(texto), {
      wrapper,
      initialProps: { texto: VAGA },
    });

    await passarOAtraso();
    rerender({ texto: `${VAGA} ` });
    await passarOAtraso();

    expect(cliente.preAnalisarVaga).toHaveBeenCalledTimes(1);
  });
});
