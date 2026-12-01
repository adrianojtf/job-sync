import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { useWatch, type UseFormReturn } from "react-hook-form";
import { useApiClient } from "../../api/api-client-context";
import type { AchadoAts, ContextoVaga, PropostaDeEncaixe } from "../../api/tipos";
import { textoParaLinhas } from "../../shared/formulario-curriculo/linhas";
import { Aviso } from "../../shared/ui/Aviso";
import { Button } from "../../shared/ui/Button";
import { Modal } from "../../shared/ui/Modal";
import { aplicarAdicaoDeSkill } from "./aplicar-adicao-de-skill";
import type { FormularioRevisao } from "./formulario-revisao";
import type { GuiaAts } from "./guia-ats";
import { indiceNoPerfil } from "./indice-no-perfil";

interface Props {
  achado: AchadoAts;
  form: UseFormReturn<FormularioRevisao>;
  contextoVaga: ContextoVaga;
  guiaAts: GuiaAts;
  /** A skill foi aplicada ao formulário: quem usa marca a nota do ATS como desatualizada. */
  aoAplicado: () => void;
  aoFechar: () => void;
}

type Etapa = "escolher" | "propostas" | "concluido";

/**
 * Adição rápida de uma skill do ATS (JOB-0050): o candidato marca as experiências em que a usou, vê o antes e o
 * depois da reescrita proposta para uma responsabilidade existente e aceita ou recusa cada uma.
 */
export function AdicionarSkillModal({
  achado,
  form,
  contextoVaga,
  guiaAts,
  aoAplicado,
  aoFechar,
}: Props) {
  const api = useApiClient();
  const skill = achado.requisito;
  const experiencias = useWatch({ control: form.control, name: "experiencias" }) ?? [];
  const [etapa, setEtapa] = useState<Etapa>("escolher");
  // Lacuna real: o ATS não achou evidência no currículo, então nada vem marcado e o candidato confirma.
  const [marcadas, setMarcadas] = useState<number[]>(
    !achado.lacuna_real && achado.indice_experiencia != null ? [achado.indice_experiencia] : [],
  );
  const [confirmou, setConfirmou] = useState(false);
  const [aceitas, setAceitas] = useState<number[]>([]);
  const [avisosDoPerfil, setAvisosDoPerfil] = useState<string[]>([]);
  const [aplicando, setAplicando] = useState(false);

  const propor = useMutation({
    mutationFn: (entrada: Parameters<typeof api.proporEncaixesDeSkill>[0]) =>
      api.proporEncaixesDeSkill(entrada),
  });
  const propostas: PropostaDeEncaixe[] = propor.data ?? [];
  const liberado = !achado.lacuna_real || confirmou;
  const ordenadas = [...marcadas].sort((a, b) => a - b);

  const alternar = (indice: number) =>
    setMarcadas((atuais) =>
      atuais.includes(indice) ? atuais.filter((i) => i !== indice) : [...atuais, indice],
    );

  const verPropostas = () => {
    const valores = form.getValues();
    const comResponsabilidades = ordenadas.filter(
      (indice) => textoParaLinhas(valores.experiencias[indice]?.responsabilidades ?? "").length > 0,
    );
    setEtapa("propostas");
    if (comResponsabilidades.length === 0) return;
    propor.mutate({
      descricao_vaga: contextoVaga.descricao_vaga,
      cargo_alvo: contextoVaga.cargo_alvo ?? "",
      idioma_alvo: contextoVaga.idioma_alvo,
      nome_completo: valores.nome_completo,
      email: valores.email,
      linkedin: valores.linkedin,
      skill,
      experiencias: comResponsabilidades.map((indice) => {
        const experiencia = valores.experiencias[indice];
        return {
          indice,
          cargo: experiencia?.cargo ?? "",
          empresa: experiencia?.empresa ?? "",
          responsabilidades: textoParaLinhas(experiencia?.responsabilidades ?? ""),
        };
      }),
    });
  };

  const aplicar = async () => {
    setAplicando(true);
    const aceitasDaTela = propostas.filter((proposta) =>
      aceitas.includes(proposta.indice_experiencia),
    );
    const resultado = aplicarAdicaoDeSkill(
      form.getValues(),
      skill,
      ordenadas,
      aceitasDaTela.map((proposta) => ({
        indiceExperiencia: proposta.indice_experiencia,
        original: proposta.original,
        nova: proposta.reescrita,
      })),
    );
    const opcoes = { shouldDirty: true, shouldTouch: true };
    resultado.experiencias.forEach((experiencia, indice) => {
      const base = `experiencias.${indice}` as const;
      form.setValue(`${base}.responsabilidades`, experiencia.responsabilidades, opcoes);
      form.setValue(`${base}.skills`, experiencia.skills, opcoes);
    });
    if (resultado.competencias) form.setValue("competencias", resultado.competencias, opcoes);
    aoAplicado();

    const avisos: string[] = [];
    if (guiaAts.gravarNoPerfil) {
      for (const indice of ordenadas) {
        const indicePerfil = indiceNoPerfil(
          guiaAts.experienciasDoPerfil,
          form.getValues().experiencias[indice],
        );
        const nome = form.getValues().experiencias[indice]?.empresa ?? `experiência ${indice + 1}`;
        if (indicePerfil < 0) {
          avisos.push(
            `A experiência em ${nome} não foi encontrada no seu perfil, então nada foi gravado nele.`,
          );
          continue;
        }
        const substituicoes = aceitasDaTela
          .filter((proposta) => proposta.indice_experiencia === indice)
          .filter(
            (proposta) =>
              !resultado.substituicoesNaoEncontradas.some(
                (perdida) => perdida.original === proposta.original,
              ),
          )
          .map((proposta) => ({ original: proposta.original, nova: proposta.reescrita }));
        try {
          const gravado = await api.aplicarAdicaoDeSkillNoPerfil(
            guiaAts.perfilIdentificador,
            indicePerfil,
            {
              skill,
              substituicoes,
            },
          );
          if ((gravado.substituicoes_nao_encontradas ?? []).length > 0) {
            avisos.push(
              `Uma responsabilidade de ${nome} não foi encontrada no seu perfil, então só a skill foi gravada nele.`,
            );
          }
        } catch (erro) {
          avisos.push(
            `Não foi possível gravar no perfil (${nome}): ${erro instanceof Error ? erro.message : "erro desconhecido"}.`,
          );
        }
      }
    }
    if (resultado.substituicoesNaoEncontradas.length > 0) {
      avisos.push(
        "Uma responsabilidade foi editada depois da proposta e não foi reescrita; a skill foi adicionada.",
      );
    }
    setAvisosDoPerfil(avisos);
    setAplicando(false);
    setEtapa("concluido");
  };

  const rodape = (() => {
    if (etapa === "escolher") {
      return (
        <>
          <Button onClick={aoFechar}>Cancelar</Button>
          {ordenadas.length > 0 ? (
            <Button variante="primary" disabled={!liberado} onClick={verPropostas}>
              Ver propostas
            </Button>
          ) : (
            <Button
              variante="primary"
              disabled={!liberado}
              carregando={aplicando}
              onClick={aplicar}
            >
              Aplicar só nas tecnologias
            </Button>
          )}
        </>
      );
    }
    if (etapa === "propostas") {
      return (
        <>
          <Button onClick={() => setEtapa("escolher")}>Voltar</Button>
          <Button
            variante="primary"
            disabled={propor.isPending}
            carregando={aplicando}
            onClick={aplicar}
          >
            Aplicar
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
      titulo={`Adicionar ${skill} ao currículo`}
      descricao="Marque só as experiências em que você realmente usou esta tecnologia."
      aoFechar={aoFechar}
      rodape={rodape}
    >
      {etapa === "escolher" && (
        <div>
          {achado.lacuna_real && (
            <Aviso tom="alerta">
              O ATS não encontrou nada sobre {skill} no seu currículo. Confirme que você usou antes
              de adicionar.
            </Aviso>
          )}
          <fieldset>
            <legend>Experiências em que você usou {skill}</legend>
            {experiencias.map((experiencia, indice) => (
              <label key={indice}>
                <input
                  type="checkbox"
                  checked={marcadas.includes(indice)}
                  onChange={() => alternar(indice)}
                />{" "}
                {`${experiencia.cargo} - ${experiencia.empresa}`}
              </label>
            ))}
          </fieldset>
          {achado.lacuna_real && (
            <label>
              <input
                type="checkbox"
                checked={confirmou}
                onChange={(e) => setConfirmou(e.target.checked)}
              />{" "}
              Confirmo que usei {skill} nas experiências selecionadas
            </label>
          )}
          <p aria-live="polite">
            {ordenadas.length === 0
              ? "Nenhuma experiência marcada: a skill entra só nas tecnologias gerais."
              : `${ordenadas.length} experiência(s) marcada(s).`}
          </p>
        </div>
      )}
      {etapa === "propostas" && (
        <div aria-live="polite">
          {propor.isPending && <p>Procurando onde {skill} cabe…</p>}
          {propor.isError && (
            <Aviso tom="erro">
              Não foi possível gerar as propostas: {propor.error.message}. A skill será adicionada
              sem reescrever responsabilidades.
            </Aviso>
          )}
          {!propor.isPending &&
            ordenadas.map((indice) => {
              const experiencia = experiencias[indice];
              const proposta = propostas.find(
                (candidata) => candidata.indice_experiencia === indice,
              );
              return (
                <section
                  key={indice}
                  aria-label={`${experiencia?.cargo} - ${experiencia?.empresa}`}
                >
                  <h3>{`${experiencia?.cargo} - ${experiencia?.empresa}`}</h3>
                  {proposta ? (
                    <>
                      <p>
                        <strong>Antes</strong>
                      </p>
                      <p>{proposta.original}</p>
                      <p>
                        <strong>Depois</strong>
                      </p>
                      <p>{proposta.reescrita}</p>
                      <label>
                        <input
                          type="checkbox"
                          checked={aceitas.includes(indice)}
                          onChange={() =>
                            setAceitas((atuais) =>
                              atuais.includes(indice)
                                ? atuais.filter((i) => i !== indice)
                                : [...atuais, indice],
                            )
                          }
                        />{" "}
                        Aceitar a reescrita da experiência {indice + 1}
                      </label>
                    </>
                  ) : (
                    <p>
                      Nenhuma responsabilidade comporta {skill}: só a skill será adicionada a esta
                      experiência.
                    </p>
                  )}
                </section>
              );
            })}
          {!propor.isPending && (
            <p>{`${ordenadas.length} experiência(s) marcada(s), ${aceitas.length} reescrita(s) aceita(s).`}</p>
          )}
        </div>
      )}
      {etapa === "concluido" && (
        <div aria-live="polite">
          <Aviso>
            {skill} adicionada ao currículo. Use Reavaliar para atualizar a nota do ATS.
          </Aviso>
          {avisosDoPerfil.map((aviso) => (
            <Aviso key={aviso} tom="alerta">
              {aviso}
            </Aviso>
          ))}
        </div>
      )}
    </Modal>
  );
}
