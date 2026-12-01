import { useState } from "react";
import { useWatch, type UseFormReturn } from "react-hook-form";
import { useApiClient } from "../../api/api-client-context";
import type { AchadoAts } from "../../api/tipos";
import { Aviso } from "../../shared/ui/Aviso";
import { Button } from "../../shared/ui/Button";
import { Field } from "../../shared/ui/Field";
import { Modal } from "../../shared/ui/Modal";
import { aplicarItens } from "./aplicar-elucidacao";
import type { FormularioRevisao } from "./formulario-revisao";
import type { GuiaAts } from "./guia-ats";
import { indiceNoPerfil } from "./indice-no-perfil";
import { SelecaoDeExperiencias } from "./SelecaoDeExperiencias";

interface Props {
  achado: AchadoAts;
  form: UseFormReturn<FormularioRevisao>;
  guiaAts: GuiaAts;
  /** O texto foi aplicado ao formulário: quem usa marca a nota do ATS como desatualizada. */
  aoAplicado: () => void;
  aoFechar: () => void;
}

/** O requisito do ATS como frase de responsabilidade, pronta para o candidato editar. */
const comoFrase = (requisito: string) => {
  const texto = requisito.trim();
  const capitalizado = texto.charAt(0).toUpperCase() + texto.slice(1);
  return /[.!?]$/.test(capitalizado) ? capitalizado : `${capitalizado}.`;
};

/**
 * Adição rápida de um ponto de responsabilidade do ATS: o candidato marca as experiências em que fez aquilo e
 * revisa o texto que entra como nova responsabilidade em cada uma. Não há reescrita por IA: o texto é do candidato.
 */
export function AdicionarResponsabilidadeModal({
  achado,
  form,
  guiaAts,
  aoAplicado,
  aoFechar,
}: Props) {
  const api = useApiClient();
  const experiencias = useWatch({ control: form.control, name: "experiencias" }) ?? [];
  // Lacuna real: o ATS não achou evidência no currículo, então nada vem marcado e o candidato confirma.
  const [marcadas, setMarcadas] = useState<number[]>(
    !achado.lacuna_real && achado.indice_experiencia != null ? [achado.indice_experiencia] : [],
  );
  const [confirmou, setConfirmou] = useState(false);
  const [texto, setTexto] = useState(comoFrase(achado.requisito));
  const [concluido, setConcluido] = useState(false);
  const [aplicando, setAplicando] = useState(false);
  const [avisos, setAvisos] = useState<string[]>([]);

  const alternar = (indice: number) =>
    setMarcadas((atuais) =>
      atuais.includes(indice) ? atuais.filter((i) => i !== indice) : [...atuais, indice],
    );
  const liberado = (!achado.lacuna_real || confirmou) && marcadas.length > 0 && texto.trim() !== "";

  const aplicar = async () => {
    setAplicando(true);
    const ordenadas = [...marcadas].sort((a, b) => a - b);
    const opcoes = { shouldDirty: true, shouldTouch: true };
    const itens = [{ destino: "RESPONSABILIDADE" as const, texto: texto.trim() }];
    for (const indice of ordenadas) {
      const alteracoes = aplicarItens(form.getValues(), indice, itens);
      if (alteracoes.experiencia) {
        form.setValue(
          `experiencias.${indice}.responsabilidades`,
          alteracoes.experiencia.responsabilidades,
          opcoes,
        );
      }
    }
    aoAplicado();

    const novos: string[] = [];
    if (guiaAts.gravarNoPerfil) {
      for (const indice of ordenadas) {
        const experiencia = form.getValues().experiencias[indice];
        const nome = experiencia?.empresa ?? `experiência ${indice + 1}`;
        const indicePerfil = indiceNoPerfil(guiaAts.experienciasDoPerfil, experiencia);
        if (indicePerfil < 0) {
          novos.push(
            `A experiência em ${nome} não foi encontrada no seu perfil, então nada foi gravado nele.`,
          );
          continue;
        }
        try {
          await api.aplicarElucidacaoNoPerfil(guiaAts.perfilIdentificador, indicePerfil, itens);
        } catch (erro) {
          novos.push(
            `Não foi possível gravar no perfil (${nome}): ${erro instanceof Error ? erro.message : "erro desconhecido"}.`,
          );
        }
      }
    }
    setAvisos(novos);
    setAplicando(false);
    setConcluido(true);
  };

  return (
    <Modal
      aberto
      titulo={`Adicionar ${achado.requisito} ao currículo`}
      descricao="Marque só as experiências em que você realmente fez isto e revise o texto."
      aoFechar={aoFechar}
      rodape={
        concluido ? (
          <Button variante="primary" onClick={aoFechar}>
            Concluir
          </Button>
        ) : (
          <>
            <Button onClick={aoFechar}>Cancelar</Button>
            <Button
              variante="primary"
              disabled={!liberado}
              carregando={aplicando}
              onClick={aplicar}
            >
              Aplicar
            </Button>
          </>
        )
      }
    >
      {!concluido && (
        <div>
          <SelecaoDeExperiencias
            assunto={achado.requisito}
            verbo="fiz"
            experiencias={experiencias}
            marcadas={marcadas}
            aoAlternar={alternar}
            lacunaReal={achado.lacuna_real}
            confirmou={confirmou}
            aoConfirmar={setConfirmou}
          />
          <Field
            tipoCampo="textarea"
            rotulo="Texto da responsabilidade"
            ajuda="Entra como uma nova responsabilidade em cada experiência marcada. Descreva só o que você fez."
            value={texto}
            onChange={(evento) => setTexto(evento.target.value)}
          />
          <p aria-live="polite">
            {marcadas.length === 0
              ? "Marque ao menos uma experiência."
              : `${marcadas.length} experiência(s) marcada(s).`}
          </p>
        </div>
      )}
      {concluido && (
        <div aria-live="polite">
          <Aviso>
            Responsabilidade adicionada ao currículo. Use Reavaliar para atualizar a nota do ATS.
          </Aviso>
          {avisos.map((aviso) => (
            <Aviso key={aviso} tom="alerta">
              {aviso}
            </Aviso>
          ))}
        </div>
      )}
    </Modal>
  );
}
