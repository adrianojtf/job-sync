import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import type { ApiClient } from "../../api/api-client";
import { ApiClientProvider } from "../../api/ApiClientProvider";
import { ApiError } from "../../api/api-error";
import type { AvaliacaoCoerencia, ContextoVaga, RascunhoCurriculoAdaptado } from "../../api/tipos";
import { useCoerenciaDoRascunho } from "./use-coerencia-do-rascunho";

const contextoVaga: ContextoVaga = {
  descricao_vaga: "Vaga com Kafka.",
  idioma_alvo: "en",
  analise_vaga: { requisitos: [], ambiguidade: [], texto_original: "Vaga com Kafka." },
};

const rascunho = (resumo: string): RascunhoCurriculoAdaptado => ({
  nome_completo: "Ana Souza",
  secoes: [{ tipo: "PERFIL", titulo: "Perfil", conteudo: resumo }],
  experiencias: [],
});

const avaliacao = (scoreGeral: number): AvaliacaoCoerencia => ({
  score_geral: scoreGeral,
  secoes: [],
});

function montar(respostas: (() => Promise<AvaliacaoCoerencia>)[]) {
  const avaliarCoerencia = vi.fn();
  respostas.forEach((resposta) => avaliarCoerencia.mockImplementationOnce(resposta));
  const cliente = { avaliarCoerencia } as unknown as ApiClient;
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ApiClientProvider cliente={cliente}>{children}</ApiClientProvider>
  );
  return { avaliarCoerencia, wrapper };
}

const resolvida = (scoreGeral: number) => () => Promise.resolve(avaliacao(scoreGeral));
const rejeitada = (erro: Error) => () => Promise.reject(erro);

function usar(wrapper: ({ children }: { children: ReactNode }) => ReactNode, texto = () => "x") {
  return renderHook(
    () =>
      useCoerenciaDoRascunho({
        habilitado: true,
        perfil: "perfil-1",
        obterRascunho: () => rascunho(texto()),
        contextoVaga,
      }),
    { wrapper },
  );
}

describe("useCoerenciaDoRascunho", () => {
  it("não avalia ao montar nem ao editar: só quando o usuário pede", async () => {
    const { avaliarCoerencia, wrapper } = montar([resolvida(70)]);
    const { result } = usar(wrapper);

    act(() => result.current.registrarEdicao("resumo"));
    await act(async () => undefined);

    expect(avaliarCoerencia).not.toHaveBeenCalled();
    expect(result.current.avaliacao).toBeNull();
    expect(result.current.carregando).toBe(false);
  });

  it("envia perfil, vaga, idioma e o rascunho como está no momento do pedido", async () => {
    let texto = "antes";
    const { avaliarCoerencia, wrapper } = montar([resolvida(70)]);
    const { result } = usar(wrapper, () => texto);

    texto = "depois da edição";
    await act(async () => result.current.avaliar());

    expect(avaliarCoerencia).toHaveBeenCalledWith({
      perfil_identificador: "perfil-1",
      descricao_vaga: "Vaga com Kafka.",
      idioma_alvo: "en",
      curriculo_em_edicao: rascunho("depois da edição"),
    });
  });

  it("fica carregando durante o pedido e guarda o resultado ao fim", async () => {
    let liberar: (valor: AvaliacaoCoerencia) => void = () => undefined;
    const { wrapper } = montar([() => new Promise<AvaliacaoCoerencia>((r) => (liberar = r))]);
    const { result } = usar(wrapper);

    act(() => result.current.avaliar());
    expect(result.current.carregando).toBe(true);
    await act(async () => liberar(avaliacao(64)));

    expect(result.current.carregando).toBe(false);
    expect(result.current.avaliacao?.score_geral).toBe(64);
    expect(result.current.scoreAnterior).toBeNull();
    expect(result.current.erro).toBeNull();
  });

  it("guarda o score geral anterior ao reavaliar, para mostrar a variação", async () => {
    const { wrapper } = montar([resolvida(62), resolvida(71)]);
    const { result } = usar(wrapper);

    await act(async () => result.current.avaliar());
    await act(async () => result.current.avaliar());

    expect(result.current.avaliacao?.score_geral).toBe(71);
    expect(result.current.scoreAnterior).toBe(62);
  });

  it("não chama a API quando está desabilitado", async () => {
    const { avaliarCoerencia, wrapper } = montar([resolvida(70)]);
    const { result } = renderHook(
      () =>
        useCoerenciaDoRascunho({
          habilitado: false,
          perfil: "perfil-1",
          obterRascunho: () => rascunho("x"),
          contextoVaga,
        }),
      { wrapper },
    );

    await act(async () => result.current.avaliar());

    expect(avaliarCoerencia).not.toHaveBeenCalled();
  });

  it("mantém uma requisição em voo: um pedido feito nesse intervalo é ignorado", async () => {
    let liberar: (valor: AvaliacaoCoerencia) => void = () => undefined;
    const { avaliarCoerencia, wrapper } = montar([
      () => new Promise<AvaliacaoCoerencia>((r) => (liberar = r)),
      resolvida(99),
    ]);
    const { result } = usar(wrapper);

    act(() => result.current.avaliar());
    act(() => result.current.avaliar());
    await act(async () => liberar(avaliacao(50)));

    expect(avaliarCoerencia).toHaveBeenCalledTimes(1);
    expect(result.current.avaliacao?.score_geral).toBe(50);
  });

  it("diz que o provedor está indisponível quando a API responde 502", async () => {
    const { wrapper } = montar([
      rejeitada(new ApiError(502, "Avaliação de coerência indisponível")),
    ]);
    const { result } = usar(wrapper);

    await act(async () => result.current.avaliar());

    expect(result.current.erro).toBe("indisponivel");
    expect(result.current.carregando).toBe(false);
  });

  it("trata os outros erros como falha e mantém a avaliação anterior", async () => {
    const { wrapper } = montar([
      resolvida(62),
      rejeitada(new ApiError(422, "Requisição inválida")),
    ]);
    const { result } = usar(wrapper);
    await act(async () => result.current.avaliar());

    await act(async () => result.current.avaliar());

    expect(result.current.erro).toBe("falha");
    expect(result.current.avaliacao?.score_geral).toBe(62);
    expect(result.current.scoreAnterior).toBeNull();
  });

  it("trata erro sem status da API (rede, tempo esgotado) como falha", async () => {
    const { wrapper } = montar([rejeitada(new Error("falhou"))]);
    const { result } = usar(wrapper);

    await act(async () => result.current.avaliar());

    expect(result.current.erro).toBe("falha");
  });

  it("uma avaliação bem-sucedida limpa o erro anterior", async () => {
    const { wrapper } = montar([rejeitada(new ApiError(502, "x")), resolvida(80)]);
    const { result } = usar(wrapper);
    await act(async () => result.current.avaliar());

    await act(async () => result.current.avaliar());

    expect(result.current.erro).toBeNull();
    expect(result.current.avaliacao?.score_geral).toBe(80);
  });

  describe("avaliação desatualizada", () => {
    it("editar uma seção marca essa seção e o rascunho inteiro como desatualizados", async () => {
      const { wrapper } = montar([resolvida(70)]);
      const { result } = usar(wrapper);
      await act(async () => result.current.avaliar());
      expect(result.current.desatualizada).toBe(false);

      act(() => result.current.registrarEdicao("experiencia:1"));

      expect(result.current.desatualizada).toBe(true);
      expect([...result.current.secoesDesatualizadas].sort()).toEqual([
        "experiencia:1",
        "rascunho_inteiro",
      ]);
    });

    it("as seções que ninguém editou continuam válidas", async () => {
      const { wrapper } = montar([resolvida(70)]);
      const { result } = usar(wrapper);
      await act(async () => result.current.avaliar());

      act(() => result.current.registrarEdicao("resumo"));

      expect(result.current.secoesDesatualizadas.has("competencias")).toBe(false);
      expect(result.current.secoesDesatualizadas.has("experiencia:0")).toBe(false);
    });

    it("reavaliar limpa a desatualização", async () => {
      const { wrapper } = montar([resolvida(70), resolvida(75)]);
      const { result } = usar(wrapper);
      await act(async () => result.current.avaliar());
      act(() => result.current.registrarEdicao("resumo"));

      await act(async () => result.current.avaliar());

      expect(result.current.desatualizada).toBe(false);
      expect(result.current.secoesDesatualizadas.size).toBe(0);
    });

    it("editar antes da primeira avaliação não marca nada como desatualizado", async () => {
      const { wrapper } = montar([resolvida(70)]);
      const { result } = usar(wrapper);

      act(() => result.current.registrarEdicao("resumo"));
      await act(async () => result.current.avaliar());

      expect(result.current.desatualizada).toBe(false);
    });

    it("uma edição feita com a requisição em voo vale depois que o resultado chega", async () => {
      let liberar: (valor: AvaliacaoCoerencia) => void = () => undefined;
      const { wrapper } = montar([() => new Promise<AvaliacaoCoerencia>((r) => (liberar = r))]);
      const { result } = usar(wrapper);

      act(() => result.current.avaliar());
      act(() => result.current.registrarEdicao("competencias"));
      await act(async () => liberar(avaliacao(60)));

      expect(result.current.desatualizada).toBe(true);
      expect(result.current.secoesDesatualizadas.has("competencias")).toBe(true);
    });

    it("uma falha não limpa a desatualização da avaliação que continua na tela", async () => {
      const { wrapper } = montar([resolvida(70), rejeitada(new ApiError(502, "x"))]);
      const { result } = usar(wrapper);
      await act(async () => result.current.avaliar());
      act(() => result.current.registrarEdicao("resumo"));

      await act(async () => result.current.avaliar());

      expect(result.current.desatualizada).toBe(true);
    });
  });

  it("não atualiza o estado depois de desmontar", async () => {
    let liberar: (valor: AvaliacaoCoerencia) => void = () => undefined;
    const { avaliarCoerencia, wrapper } = montar([
      () => new Promise<AvaliacaoCoerencia>((r) => (liberar = r)),
    ]);
    const { result, unmount } = usar(wrapper);
    act(() => result.current.avaliar());
    unmount();

    await act(async () => liberar(avaliacao(50)));

    expect(avaliarCoerencia).toHaveBeenCalledTimes(1);
  });
});
