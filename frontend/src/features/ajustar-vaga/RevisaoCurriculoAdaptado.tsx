import { useEffect, useId, useMemo, useRef, useState, type ComponentProps } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";
import type {
  AchadoAts,
  AnaliseAts,
  ContextoVaga,
  RascunhoCurriculoAdaptado,
} from "../../api/tipos";
import {
  CAMPOS_EXPERIENCIA_ADAPTADA,
  EXPERIENCIA_ADAPTADA_VAZIA,
  type ExperienciaFormulario,
} from "../../shared/formulario-curriculo/campos-curriculo";
import estilosDoFormulario from "../../shared/formulario-curriculo/FormularioCurriculo.module.css";
import {
  categoriasDeTexto,
  categoriasParaTexto,
} from "../../shared/formulario-curriculo/competencias";
import { EditorCompetencias } from "../../shared/formulario-curriculo/EditorCompetencias";
import { AvisoAlteracoesNaoSalvas } from "../../shared/formulario-curriculo/AvisoAlteracoesNaoSalvas";
import { ListaItensCurriculo } from "../../shared/formulario-curriculo/ListaItensCurriculo";
import { PainelDadosPessoais } from "../../shared/formulario-curriculo/PainelDadosPessoais";
import { SugestaoCampo } from "../../shared/formulario-curriculo/SugestaoCampo";
import { SugestaoIA } from "../../shared/formulario-curriculo/SugestaoIA";
import { useSugestoes } from "../../shared/formulario-curriculo/use-sugestoes";
import { Aviso } from "../../shared/ui/Aviso";
import { BarraDeAcoes } from "../../shared/ui/BarraDeAcoes";
import { Button } from "../../shared/ui/Button";
import { ConfirmacaoModal } from "../../shared/ui/ConfirmacaoModal";
import { Field } from "../../shared/ui/Field";
import { Panel } from "../../shared/ui/Panel";
import { AvaliarExperienciaModal } from "../perfil/AvaliarExperienciaModal";
import { AjusteTecnologiaLista } from "./AjusteTecnologiaLista";
import { ChipsDaExperienciaAdaptada } from "./ChipsDaExperienciaAdaptada";
import { PontosParaConferir } from "./PontosParaConferir";
import { SecoesRecolhiveis } from "./SecoesRecolhiveis";
import estilos from "./RevisaoCurriculoAdaptado.module.css";
import { LacunasTecnologiaAviso } from "./LacunasTecnologiaAviso";
import { useAuditoriaDoRascunho } from "./use-auditoria-do-rascunho";
import { useCompletudeDoPerfil } from "./use-completude-do-perfil";
import { SkillsDaExperiencia } from "./SkillsDaExperiencia";
import { AdicionarResponsabilidadeModal } from "./AdicionarResponsabilidadeModal";
import { AdicionarSkillModal } from "./AdicionarSkillModal";
import { achadosDaExperiencia, achadosDasTecnologias, achadosDoResumo } from "./achados-por-secao";
import { CompletarPerfil } from "./CompletarPerfil";
import { ElucidarEMelhorar } from "./ElucidarEMelhorar";
import type { GuiaAts } from "./guia-ats";
import { PainelAts } from "./PainelAts";
import { PainelCoerencia } from "./PainelCoerencia";
import { chaveDoCampoEditado, type ChaveDaSecao } from "./coerencia-por-secao";
import { SugestaoExperienciaAdaptada } from "./SugestaoExperienciaAdaptada";
import { useAtsDoRascunho } from "./use-ats-do-rascunho";
import { useCoerenciaDoRascunho } from "./use-coerencia-do-rascunho";
import {
  experienciaAdaptadaParaAvaliacao,
  curriculoAtualDoFormulario,
  formularioParaRascunho,
  rascunhoParaFormulario,
  tituloCompetencias,
  tituloSecaoPerfil,
  type FormularioRevisao,
  type TipoSecao,
} from "./formulario-revisao";

interface Props {
  rascunho: RascunhoCurriculoAdaptado;
  /** Vaga usada na adaptação: orienta as sugestões de IA de cada bloco. */
  contextoVaga: ContextoVaga;
  gerando: boolean;
  erro?: string;
  /** O segundo argumento só vem quando o usuário escolheu gerar mesmo com pendências críticas. */
  aoConfirmar: (
    rascunho: RascunhoCurriculoAdaptado,
    opcoes?: { criticasReconhecidas: true },
  ) => void;
  aoVoltar: () => void;
  /** "edicao": currículo já salvo (JOB-0041); salvar gera o PDF de novo, e voltar não perde a vaga. */
  modo?: "revisao" | "edicao";
  /** Liga a edição guiada por ATS (JOB-0049): nota sobre o texto atual e melhorias guiadas pelos achados. */
  guiaAts?: GuiaAts;
}

/** Bloco de cada seção de texto, com os mesmos títulos da tela de cadastro (Meu perfil). */
const SECOES_TEXTO: Partial<
  Record<TipoSecao, { titulo: string; rotulo: string; ajuda?: string; sugerir?: boolean }>
> = {
  EXPERIENCIAS: {
    titulo: "Experiências profissionais",
    rotulo: "Experiências",
    ajuda: "Separe cada experiência por uma linha em branco.",
    sugerir: true,
  },
  FORMACAO: { titulo: "Formação acadêmica", rotulo: "Formação" },
  CERTIFICACOES: { titulo: "Certificações", rotulo: "Certificações" },
  IDIOMAS: { titulo: "Idiomas", rotulo: "Idiomas" },
};

/**
 * Revisão do currículo adaptado pela IA antes do PDF (JOB-0033). Todas as seções ficam
 * editáveis ao mesmo tempo; a confirmação é única e envia o estado atual de todas elas.
 */
export function RevisaoCurriculoAdaptado({
  rascunho,
  contextoVaga,
  gerando,
  erro,
  aoConfirmar,
  aoVoltar,
  modo = "revisao",
  guiaAts,
}: Props) {
  const emEdicao = modo === "edicao";
  const valoresIniciais = useMemo(() => rascunhoParaFormulario(rascunho), [rascunho]);
  const form = useForm<FormularioRevisao>({ defaultValues: valoresIniciais });
  const { isDirty } = form.formState;
  const competenciasAtuais = useWatch({ control: form.control, name: "competencias" });
  const [confirmandoSaida, setConfirmandoSaida] = useState(false);
  // O "Voltar" já confirmado libera a saída, para o aviso de navegação não perguntar de novo.
  const saidaConfirmada = useRef(false);
  // A análise que estava na tela quando uma melhoria foi aplicada: enquanto ela for a atual, a nota está defasada.
  const [analiseDefasada, setAnaliseDefasada] = useState<AnaliseAts | null>(null);
  const [achadoEmAdicao, setAchadoEmAdicao] = useState<AchadoAts | null>(null);
  const [experienciaAvaliada, setExperienciaAvaliada] = useState<ExperienciaFormulario | null>(
    null,
  );
  const experienciasEstruturadas = rascunho.experiencias != null;
  const sugestoes = useSugestoes(contextoVaga);

  const idTitulo = useId();
  const titulo = useRef<HTMLHeadingElement>(null);
  useEffect(() => titulo.current?.focus(), []);

  const ats = useAtsDoRascunho({
    habilitado: guiaAts !== undefined,
    obterRascunho: () => formularioParaRascunho(form.getValues(), rascunho),
    contextoVaga,
  });
  const coerencia = useCoerenciaDoRascunho({
    habilitado: guiaAts !== undefined,
    perfil: guiaAts?.perfilIdentificador ?? "",
    obterRascunho: () => formularioParaRascunho(form.getValues(), rascunho),
    contextoVaga,
  });
  const { registrarEdicao } = coerencia;
  const auditoria = useAuditoriaDoRascunho({
    habilitado: guiaAts !== undefined && experienciasEstruturadas,
    perfil: guiaAts?.perfilIdentificador ?? "",
    analiseVaga: contextoVaga.analise_vaga,
    pendenciasIniciais: rascunho.pendencias ?? [],
    obterRascunho: () => formularioParaRascunho(form.getValues(), rascunho),
  });
  const registrarEdicaoNaAuditoria = auditoria.registrarEdicao;
  const completude = useCompletudeDoPerfil({
    habilitado: guiaAts !== undefined && experienciasEstruturadas,
    perfil: guiaAts?.perfilIdentificador ?? "",
    analiseVaga: contextoVaga.analise_vaga,
  });
  useEffect(
    () =>
      form.subscribe({
        formState: { values: true },
        callback: ({ name }) => {
          registrarEdicao(chaveDoCampoEditado(name));
          registrarEdicaoNaAuditoria();
        },
      }),
    [form, registrarEdicao, registrarEdicaoNaAuditoria],
  );
  const competenciasRef = useRef<HTMLDivElement>(null);
  const irParaSecao = (chave: ChaveDaSecao) => {
    if (chave === "resumo") form.setFocus("resumo_profissional");
    else if (chave === "competencias")
      competenciasRef.current?.querySelector<HTMLElement>("input, textarea, button")?.focus();
    else if (chave.startsWith("experiencia:")) {
      const numero = Number(chave.slice("experiencia:".length)) + 1;
      document
        .querySelector(`[role="group"][aria-label="Experiência ${numero}"]`)
        ?.querySelector<HTMLElement>("button[aria-expanded]")
        ?.focus();
    }
  };
  const experienciasAtuais = useWatch({ control: form.control, name: "experiencias" });
  const rotulosDasExperiencias = (experienciasAtuais ?? []).map(
    (experiencia) => `${experiencia.cargo} - ${experiencia.empresa}`,
  );

  const achados = ats.analise?.achados ?? [];
  const elucidar = (
    propriedades: Pick<
      ComponentProps<typeof ElucidarEMelhorar>,
      "secao" | "indiceExperiencia" | "rotulo" | "achados"
    >,
  ) =>
    guiaAts && (
      <ElucidarEMelhorar
        {...propriedades}
        form={form}
        contextoVaga={contextoVaga}
        guiaAts={guiaAts}
        aoAplicado={() => setAnaliseDefasada(ats.analise)}
      />
    );

  const criticas = auditoria.pendencias.filter((p) => p.severidade === "CRITICA").length;
  const confirmar = form.handleSubmit((valores) => {
    const confirmado = formularioParaRascunho(valores, rascunho);
    if (criticas > 0) aoConfirmar(confirmado, { criticasReconhecidas: true });
    else aoConfirmar(confirmado);
  });
  const voltar = () => (isDirty ? setConfirmandoSaida(true) : aoVoltar());

  const ajustesDeTecnologia = rascunho.ajustes_tecnologia ?? [];
  const lacunas = emEdicao
    ? []
    : lacunasPendentes(rascunho.lacunas_tecnologia ?? [], competenciasAtuais);
  const pontosParaConferir =
    Number(experienciasEstruturadas) +
    Number(ajustesDeTecnologia.length > 0) +
    Number(lacunas.length > 0);

  return (
    <section aria-labelledby={idTitulo}>
      <div className={estilos.cabecalho}>
        <h2 id={idTitulo} ref={titulo} tabIndex={-1}>
          {emEdicao ? "Edite o currículo adaptado" : "Revise o currículo adaptado"}
        </h2>
        <p>
          {emEdicao
            ? "Ao salvar, o PDF é gerado de novo com o conteúdo editado."
            : "Revise o conteúdo sugerido pela IA. O PDF só será gerado quando você confirmar."}
        </p>
      </div>

      <div className={`${estilos.pagina} ${guiaAts ? estilos.comLateral : ""}`}>
        <div className={estilos.principal}>
          <PontosParaConferir
            quantidade={
              pontosParaConferir + (completude.perguntas.length > 0 || completude.mensagem ? 1 : 0)
            }
            pendencias={auditoria.pendencias}
            aoIrParaSecao={() => irParaSecao("experiencia:0")}
          >
            {experienciasEstruturadas && (
              <Aviso tom="alerta">
                A IA pode ter estimado métricas e volumes nas experiências, trocado tecnologias por
                equivalentes pedidas na vaga e citado atividades comuns ao seu cargo. Confirme que
                os números são verdadeiros e que você consegue defender em entrevista o que a IA
                ajustou antes de gerar o PDF.
              </Aviso>
            )}
            <AjusteTecnologiaLista ajustes={ajustesDeTecnologia} />
            <LacunasTecnologiaAviso lacunas={lacunas} />
            <CompletarPerfil
              perguntas={completude.perguntas}
              aoGravar={(respondidas) => void completude.gravar(respondidas)}
              gravando={completude.gravando}
              mensagem={completude.mensagem}
            />
          </PontosParaConferir>

          <AvisoAlteracoesNaoSalvas alterado={isDirty} saidaConfirmada={saidaConfirmada} />
          <form onSubmit={confirmar} noValidate className={estilosDoFormulario.secoes}>
            <PainelDadosPessoais
              form={form}
              emailObrigatorio={false}
              campoDoTitulo={
                <Field
                  rotulo="Título sob o nome"
                  ajuda="Vem do cargo da vaga, só quando você o exerceu. Edite ou deixe vazio; o PDF sai com o que estiver aqui."
                  {...form.register("titulo")}
                />
              }
              recolhivel={{ resumoSempreVisivel: true }}
              sugerirResumo={sugestoes.secao("PERFIL", tituloSecaoPerfil(rascunho), () =>
                curriculoAtualDoFormulario(form.getValues()),
              )}
              complementoResumo={elucidar({
                secao: "resumo",
                rotulo: "resumo",
                achados: achadosDoResumo(achados),
              })}
            />

            {experienciasEstruturadas && (
              <ListaItensCurriculo
                form={form}
                nome="experiencias"
                titulo="Experiências profissionais"
                subtitulo="Da mais recente para a mais antiga. Abra um cartão para editar."
                rotuloItem="Experiência"
                itemVazio={EXPERIENCIA_ADAPTADA_VAZIA}
                campos={CAMPOS_EXPERIENCIA_ADAPTADA}
                modo="cartao"
                resumoDoItem={(experiencia, indice) => ({
                  titulo: experiencia.cargo,
                  subtitulo: experiencia.empresa,
                  meta: experiencia.periodo,
                  inicial: experiencia.empresa,
                  chips: (
                    <ChipsDaExperienciaAdaptada
                      experiencia={experiencia}
                      pontosDoAts={achadosDaExperiencia(achados, indice).length}
                    />
                  ),
                })}
                complementoItem={(indice) => (
                  <>
                    <SkillsDaExperiencia form={form} indice={indice} />
                    <SugestaoExperienciaAdaptada
                      form={form}
                      indice={indice}
                      contextoVaga={contextoVaga}
                    />
                    {elucidar({
                      secao: "experiencia",
                      indiceExperiencia: indice,
                      rotulo: `experiência ${indice + 1}`,
                      achados: achadosDaExperiencia(achados, indice),
                    })}
                  </>
                )}
                acoesItem={(indice) => (
                  <Button
                    aria-label={`Avaliar experiência ${indice + 1}`}
                    onClick={() =>
                      setExperienciaAvaliada(
                        experienciaAdaptadaParaAvaliacao(form.getValues(`experiencias.${indice}`)),
                      )
                    }
                  >
                    Avaliar
                  </Button>
                )}
              />
            )}

            <div ref={competenciasRef}>
              <Controller
                control={form.control}
                name="competencias"
                render={({ field }) => (
                  <EditorCompetencias
                    valor={field.value}
                    aoMudar={field.onChange}
                    titulo="Competências"
                    complemento={
                      <>
                        <SugestaoIA
                          rotuloBloco="tecnologias"
                          textoAtual={categoriasParaTexto(field.value)}
                          sugerir={sugestoes.secao("TECNOLOGIAS", tituloCompetencias(rascunho))}
                          aplicar={(texto) => field.onChange(categoriasDeTexto(texto))}
                        />
                        {elucidar({
                          secao: "tecnologias",
                          rotulo: "tecnologias",
                          achados: achadosDasTecnologias(achados),
                        })}
                      </>
                    }
                  />
                )}
              />
            </div>

            {valoresIniciais.secoes.map((secao, indice) => {
              const bloco = SECOES_TEXTO[secao.tipo];
              if (!bloco?.sugerir) return null;
              return (
                <Panel key={secao.tipo} titulo={bloco.titulo}>
                  <Field
                    tipoCampo="textarea"
                    rotulo={bloco.rotulo}
                    ajuda={bloco.ajuda}
                    {...form.register(`secoes.${indice}.conteudo`)}
                  />
                  <SugestaoCampo
                    form={form}
                    campo={`secoes.${indice}.conteudo`}
                    rotuloBloco={bloco.rotulo.toLowerCase()}
                    sugerir={sugestoes.secao(secao.tipo, secao.titulo)}
                  />
                </Panel>
              );
            })}

            <SecoesRecolhiveis
              form={form}
              secoes={valoresIniciais.secoes.flatMap((secao, indice) => {
                const bloco = SECOES_TEXTO[secao.tipo];
                return bloco && !bloco.sugerir
                  ? [{ indice, titulo: bloco.titulo, rotulo: bloco.rotulo }]
                  : [];
              })}
            />

            {erro && <Aviso tom="erro">Não foi possível gerar o PDF: {erro}</Aviso>}

            <BarraDeAcoes
              rotulo="Ações do currículo"
              pendente={isDirty}
              estado={isDirty ? "Alterações não confirmadas" : "Sem alterações"}
            >
              <Button onClick={voltar}>{emEdicao ? "Voltar" : "Voltar para a vaga"}</Button>
              <Button type="submit" variante="primary" carregando={gerando}>
                {gerando
                  ? "Gerando PDF…"
                  : criticas > 0
                    ? `${emEdicao ? "Salvar" : "Gerar"} mesmo assim (${criticas} ${criticas === 1 ? "crítica pendente" : "críticas pendentes"})`
                    : emEdicao
                      ? "Salvar alterações"
                      : "Confirmar e gerar PDF"}
              </Button>
            </BarraDeAcoes>
          </form>
        </div>

        {guiaAts && (
          <div className={estilos.lateral}>
            <aside aria-label="Painel de coerência">
              <PainelCoerencia
                avaliacao={coerencia.avaliacao}
                scoreAnterior={coerencia.scoreAnterior}
                carregando={coerencia.carregando}
                erro={coerencia.erro}
                secoesDesatualizadas={coerencia.secoesDesatualizadas}
                aoAvaliar={coerencia.avaliar}
                aoIrParaSecao={irParaSecao}
              />
            </aside>
            <aside aria-label="Painel do ATS">
              <PainelAts
                analise={ats.analise}
                notaAnterior={ats.notaAnterior}
                carregando={ats.carregando}
                erro={ats.erro}
                rotulosDasExperiencias={rotulosDasExperiencias}
                aoReavaliar={ats.reavaliar}
                desatualizada={analiseDefasada !== null && analiseDefasada === ats.analise}
                aoAdicionar={setAchadoEmAdicao}
              />
            </aside>
          </div>
        )}
      </div>

      <ConfirmacaoModal
        aberto={confirmandoSaida}
        titulo={emEdicao ? "Descartar a edição?" : "Descartar a revisão?"}
        descricao="As alterações feitas no currículo adaptado serão perdidas."
        rotuloConfirmar="Descartar alterações"
        aoConfirmar={() => {
          saidaConfirmada.current = true;
          aoVoltar();
        }}
        aoCancelar={() => setConfirmandoSaida(false)}
      />
      {guiaAts && achadoEmAdicao?.destino === "SKILL" && (
        <AdicionarSkillModal
          achado={achadoEmAdicao}
          form={form}
          contextoVaga={contextoVaga}
          guiaAts={guiaAts}
          aoAplicado={() => setAnaliseDefasada(ats.analise)}
          aoFechar={() => setAchadoEmAdicao(null)}
        />
      )}
      {guiaAts && achadoEmAdicao?.destino === "RESPONSABILIDADE" && (
        <AdicionarResponsabilidadeModal
          contextoVaga={contextoVaga}
          achado={achadoEmAdicao}
          form={form}
          guiaAts={guiaAts}
          aoAplicado={() => setAnaliseDefasada(ats.analise)}
          aoFechar={() => setAchadoEmAdicao(null)}
        />
      )}
      <AvaliarExperienciaModal
        experiencia={experienciaAvaliada}
        aoFechar={() => setExperienciaAvaliada(null)}
      />
    </section>
  );
}

/** As lacunas que o usuário já adicionou como tag deixam de aparecer (sem diferenciar a caixa). */
function lacunasPendentes(
  lacunas: string[],
  competencias: { tags: string[] }[] | undefined,
): string[] {
  const tags = new Set(
    (competencias ?? []).flatMap((categoria) => categoria.tags.map((tag) => tag.toLowerCase())),
  );
  return lacunas.filter((lacuna) => !tags.has(lacuna.toLowerCase()));
}
