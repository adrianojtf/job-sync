import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useWatch, type UseFormReturn } from "react-hook-form";
import { useApiClient } from "../../api/api-client-context";
import type { AchadoAts, ContextoVaga, ElucidacaoEntrada } from "../../api/tipos";
import { SugestaoIA } from "../../shared/formulario-curriculo/SugestaoIA";
import { useSugestoes } from "../../shared/formulario-curriculo/use-sugestoes";
import { Aviso } from "../../shared/ui/Aviso";
import { Button } from "../../shared/ui/Button";
import { Field } from "../../shared/ui/Field";
import { Modal } from "../../shared/ui/Modal";
import { aplicarItens, type AlvoDaElucidacao } from "./aplicar-elucidacao";
import { ROTULO_DESTINO, type Destino } from "./destinos";
import { formularioParaExperienciaAdaptada, type FormularioRevisao } from "./formulario-revisao";
import type { GuiaAts } from "./guia-ats";

const OPCOES_DESTINO = (Object.keys(ROTULO_DESTINO) as Destino[]).map((valor) => ({
  valor,
  rotulo: ROTULO_DESTINO[valor],
}));

interface Props {
  secao: "resumo" | "experiencia" | "tecnologias";
  /** Posição da experiência no formulário; só para a seção "experiencia". */
  indiceExperiencia?: number;
  /** Nome da seção nos rótulos acessíveis, por exemplo "experiência 1". */
  rotulo: string;
  achados: AchadoAts[];
  form: UseFormReturn<FormularioRevisao>;
  contextoVaga: ContextoVaga;
  guiaAts: GuiaAts;
  /** O conteúdo foi aplicado ao formulário: quem usa reavalia o ATS. */
  aoAplicado: () => void;
}

/** "Elucidar e melhorar" de uma seção: pergunta o que falta ao achado do ATS, redige e aplica (JOB-0049). */
export function ElucidarEMelhorar(props: Props) {
  const [aberto, setAberto] = useState(false);
  return (
    <>
      <Button
        variante="text"
        aria-label={`Elucidar e melhorar ${props.rotulo}`}
        onClick={() => setAberto(true)}
      >
        Elucidar e melhorar
      </Button>
      {aberto && <Dialogo {...props} aoFechar={() => setAberto(false)} />}
    </>
  );
}

interface ItemEmEdicao {
  incluir: boolean;
  destino: Destino;
  texto: string;
}

type Etapa = "escolher" | "perguntas" | "itens" | "concluido";

function Dialogo({
  secao,
  indiceExperiencia,
  rotulo,
  achados,
  form,
  contextoVaga,
  guiaAts,
  aoAplicado,
  aoFechar,
}: Props & { aoFechar: () => void }) {
  const api = useApiClient();
  const sugestoes = useSugestoes(contextoVaga);
  const experiencias = useWatch({ control: form.control, name: "experiencias" }) ?? [];
  const [etapa, setEtapa] = useState<Etapa>("escolher");
  const [requisito, setRequisito] = useState(achados[0]?.requisito ?? "");
  const achado = achados.find((candidato) => candidato.requisito === requisito) ?? achados[0];
  const [destino, setDestino] = useState<Destino | null>(null);
  const [alvoEscolhido, setAlvoEscolhido] = useState<string | null>(null);
  const [respostas, setRespostas] = useState<string[]>([]);
  const [itens, setItens] = useState<ItemEmEdicao[]>([]);
  const [avisoDoPerfil, setAvisoDoPerfil] = useState<string | null>(null);

  const alvoPadrao =
    secao === "experiencia"
      ? String(indiceExperiencia ?? 0)
      : secao === "resumo"
        ? "resumo"
        : String(achado?.indice_experiencia ?? 0);
  const alvo: AlvoDaElucidacao =
    (alvoEscolhido ?? alvoPadrao) === "resumo" ? "resumo" : Number(alvoEscolhido ?? alvoPadrao);
  const destinoAtual = destino ?? achado?.destino ?? "RESPONSABILIDADE";

  const perguntar = useMutation({
    mutationFn: (entrada: ElucidacaoEntrada) => api.gerarPerguntasDeElucidacao(entrada),
  });
  const redigir = useMutation({
    mutationFn: (
      entrada: ElucidacaoEntrada & { respostas: { pergunta: string; resposta: string }[] },
    ) => api.redigirElucidacao(entrada),
  });

  const montarEntrada = (): ElucidacaoEntrada => {
    const valores = form.getValues();
    const experiencia = typeof alvo === "number" ? valores.experiencias[alvo] : undefined;
    return {
      descricao_vaga: contextoVaga.descricao_vaga,
      cargo_alvo: contextoVaga.cargo_alvo ?? "",
      idioma_alvo: contextoVaga.idioma_alvo,
      nome_completo: valores.nome_completo,
      email: valores.email,
      linkedin: valores.linkedin,
      achado: {
        requisito: achado?.requisito ?? "",
        lacuna_real: achado?.lacuna_real ?? false,
        destino: destinoAtual,
        tipo_evidencia: achado?.tipo_evidencia ?? "USO",
        indice_experiencia: typeof alvo === "number" ? alvo : null,
      },
      experiencia: experiencia ? formularioParaExperienciaAdaptada(experiencia) : null,
    };
  };

  const gerarPerguntas = () =>
    perguntar.mutate(montarEntrada(), {
      onSuccess: (perguntas) => {
        setRespostas(perguntas.map(() => ""));
        setEtapa("perguntas");
      },
    });

  const perguntas = perguntar.data ?? [];
  const faltaObrigatoria = perguntas.some(
    (pergunta, posicao) => pergunta.obrigatoria && (respostas[posicao] ?? "").trim() === "",
  );

  const redigirTexto = () =>
    redigir.mutate(
      {
        ...montarEntrada(),
        respostas: perguntas.map((pergunta, posicao) => ({
          pergunta: pergunta.texto,
          resposta: respostas[posicao] ?? "",
        })),
      },
      {
        onSuccess: (recebidos) => {
          setItens(
            recebidos.map((item) => ({ incluir: true, destino: item.destino, texto: item.texto })),
          );
          setEtapa("itens");
        },
      },
    );

  const atualizarItem = (posicao: number, alteracao: Partial<ItemEmEdicao>) =>
    setItens((atuais) =>
      atuais.map((item, indice) => (indice === posicao ? { ...item, ...alteracao } : item)),
    );

  const gravarNoPerfil = useMutation({
    mutationFn: (dados: { indice: number; aprovados: ItemEmEdicao[] }) =>
      api.aplicarElucidacaoNoPerfil(
        guiaAts.perfilIdentificador,
        dados.indice,
        dados.aprovados.map(({ destino: alvoDoItem, texto }) => ({ destino: alvoDoItem, texto })),
      ),
  });

  const aplicar = async () => {
    const aprovados = itens.filter((item) => item.incluir && item.texto.trim() !== "");
    const alteracoes = aplicarItens(form.getValues(), alvo, aprovados);
    const opcoes = { shouldDirty: true, shouldTouch: true };
    if (alteracoes.resumo_profissional !== undefined) {
      form.setValue("resumo_profissional", alteracoes.resumo_profissional, opcoes);
    }
    if (alteracoes.experiencia && typeof alvo === "number") {
      const base = `experiencias.${alvo}` as const;
      form.setValue(`${base}.contexto`, alteracoes.experiencia.contexto, opcoes);
      form.setValue(`${base}.responsabilidades`, alteracoes.experiencia.responsabilidades, opcoes);
      form.setValue(`${base}.conquistas`, alteracoes.experiencia.conquistas, opcoes);
      form.setValue(`${base}.skills`, alteracoes.experiencia.skills, opcoes);
    }
    if (alteracoes.competencias) form.setValue("competencias", alteracoes.competencias, opcoes);
    aoAplicado();

    if (guiaAts.gravarNoPerfil && typeof alvo === "number" && aprovados.length > 0) {
      const experiencia = experiencias[alvo];
      const indice = guiaAts.experienciasDoPerfil.findIndex(
        (candidata) =>
          candidata.cargo.trim().toLowerCase() === experiencia?.cargo.trim().toLowerCase() &&
          candidata.empresa.trim().toLowerCase() === experiencia?.empresa.trim().toLowerCase(),
      );
      if (indice < 0) {
        setAvisoDoPerfil(
          "Esta experiência não foi encontrada no seu perfil, então nada foi gravado nele.",
        );
      } else {
        try {
          await gravarNoPerfil.mutateAsync({ indice, aprovados });
        } catch (erro) {
          setAvisoDoPerfil(
            `Não foi possível gravar no perfil: ${erro instanceof Error ? erro.message : "erro desconhecido"}.`,
          );
        }
      }
    }
    setEtapa("concluido");
  };

  const rodape = (() => {
    if (etapa === "escolher") {
      return (
        <>
          <Button onClick={aoFechar}>Cancelar</Button>
          <Button
            variante="primary"
            disabled={!achado}
            carregando={perguntar.isPending}
            onClick={gerarPerguntas}
          >
            Gerar perguntas
          </Button>
        </>
      );
    }
    if (etapa === "perguntas") {
      return (
        <>
          <Button onClick={() => setEtapa("escolher")}>Voltar</Button>
          <Button
            variante="primary"
            disabled={faltaObrigatoria}
            carregando={redigir.isPending}
            onClick={redigirTexto}
          >
            Redigir texto
          </Button>
        </>
      );
    }
    if (etapa === "itens") {
      return (
        <>
          <Button onClick={() => setEtapa("perguntas")}>Voltar</Button>
          <Button
            variante="primary"
            disabled={!itens.some((item) => item.incluir && item.texto.trim() !== "")}
            carregando={gravarNoPerfil.isPending}
            onClick={aplicar}
          >
            Aplicar ao currículo
          </Button>
        </>
      );
    }
    return (
      <Button variante="primary" onClick={aoFechar}>
        Concluir
      </Button>
    );
  })();

  return (
    <Modal
      aberto
      titulo="Elucidar e melhorar"
      descricao={`Seção: ${rotulo}. Responda só o que for verdade: o texto usa apenas o que você informar.`}
      aoFechar={aoFechar}
      rodape={rodape}
    >
      {achados.length === 0 && <Aviso>O ATS não apontou nada a elucidar para esta seção.</Aviso>}
      {achado && etapa === "escolher" && (
        <div>
          <fieldset>
            <legend>Ponto apontado pelo ATS</legend>
            {achados.map((candidato) => (
              <label key={candidato.requisito}>
                <input
                  type="radio"
                  name="achado"
                  checked={candidato.requisito === achado.requisito}
                  onChange={() => {
                    setRequisito(candidato.requisito);
                    setDestino(null);
                  }}
                />{" "}
                {candidato.requisito} ·{" "}
                {candidato.lacuna_real ? "Lacuna real" : "Ajuste de redação"}
              </label>
            ))}
          </fieldset>
          {secao !== "experiencia" && (
            <Field
              tipoCampo="select"
              rotulo="Onde isto aconteceu"
              value={alvoEscolhido ?? alvoPadrao}
              onChange={(evento) => setAlvoEscolhido(evento.target.value)}
              opcoes={[
                ...(secao === "resumo" ? [{ valor: "resumo", rotulo: "Resumo profissional" }] : []),
                ...experiencias.map((experiencia, posicao) => ({
                  valor: String(posicao),
                  rotulo: `${experiencia.cargo} - ${experiencia.empresa}`,
                })),
              ]}
            />
          )}
          {alvo !== "resumo" && (
            <Field
              tipoCampo="select"
              rotulo="Onde o texto entra"
              value={destinoAtual}
              onChange={(evento) => setDestino(evento.target.value as Destino)}
              opcoes={OPCOES_DESTINO}
            />
          )}
          {perguntar.isError && (
            <Aviso tom="erro">Não foi possível gerar as perguntas: {perguntar.error.message}</Aviso>
          )}
        </div>
      )}
      {etapa === "perguntas" && (
        <div>
          {perguntas.map((pergunta, posicao) => (
            <Field
              key={pergunta.texto}
              tipoCampo="textarea"
              rotulo={pergunta.obrigatoria ? pergunta.texto : `${pergunta.texto} (opcional)`}
              value={respostas[posicao] ?? ""}
              onChange={(evento) =>
                setRespostas((atuais) =>
                  atuais.map((resposta, indice) =>
                    indice === posicao ? evento.target.value : resposta,
                  ),
                )
              }
            />
          ))}
          {redigir.isError && (
            <Aviso tom="erro">Não foi possível redigir o texto: {redigir.error.message}</Aviso>
          )}
        </div>
      )}
      {etapa === "itens" && (
        <div>
          {itens.length === 0 && (
            <Aviso tom="alerta">As respostas não sustentaram nenhum texto novo.</Aviso>
          )}
          {itens.map((item, posicao) => {
            const numero = posicao + 1;
            return (
              <div key={posicao} role="group" aria-label={`Item ${numero}`}>
                <label>
                  <input
                    type="checkbox"
                    checked={item.incluir}
                    onChange={(evento) =>
                      atualizarItem(posicao, { incluir: evento.target.checked })
                    }
                  />{" "}
                  Aplicar item {numero}
                </label>
                {alvo !== "resumo" && (
                  <Field
                    tipoCampo="select"
                    rotulo={`Destino do item ${numero}`}
                    value={item.destino}
                    onChange={(evento) =>
                      atualizarItem(posicao, { destino: evento.target.value as Destino })
                    }
                    opcoes={OPCOES_DESTINO}
                  />
                )}
                <Field
                  tipoCampo="textarea"
                  rotulo={`Texto do item ${numero}`}
                  value={item.texto}
                  onChange={(evento) => atualizarItem(posicao, { texto: evento.target.value })}
                />
                {item.destino !== "SKILL" && (
                  <SugestaoIA
                    rotuloBloco={`item ${numero}`}
                    textoAtual={item.texto}
                    sugerir={
                      alvo === "resumo"
                        ? sugestoes.secao("PERFIL", "Perfil")
                        : sugestoes.secao("EXPERIENCIAS", "Experiências")
                    }
                    aplicar={(texto) => atualizarItem(posicao, { texto })}
                  />
                )}
              </div>
            );
          })}
        </div>
      )}
      {etapa === "concluido" && (
        <div aria-live="polite">
          <Aviso>Itens aplicados ao currículo. A nota do ATS será reavaliada.</Aviso>
          {avisoDoPerfil && <Aviso tom="alerta">{avisoDoPerfil}</Aviso>}
        </div>
      )}
    </Modal>
  );
}
