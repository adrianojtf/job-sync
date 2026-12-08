import { useState } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";
import type { ExperienciaParaIA, PerfilEstruturado } from "../../api/tipos";
import { CabecalhoPagina } from "../../app/CabecalhoPagina";
import { usePerfilAtivo } from "../../shared/sessao/use-perfil-ativo";
import {
  CAMPO_PERIODO_VALIDADO,
  CAMPOS_EXPERIENCIA_PERFIL,
} from "../../shared/formulario-curriculo/campos-curriculo";
import { AvisoAlteracoesNaoSalvas } from "../../shared/formulario-curriculo/AvisoAlteracoesNaoSalvas";
import { LIMITE_DE_ITENS } from "../../shared/formulario-curriculo/limites";
import { chaveDeAno, chaveDePeriodo, validarAno } from "../../shared/formulario-curriculo/periodo";
import estilos from "../../shared/formulario-curriculo/FormularioCurriculo.module.css";
import { ListaItensCurriculo } from "../../shared/formulario-curriculo/ListaItensCurriculo";
import { ListaDeTecnologias } from "../../shared/formulario-curriculo/ListaDeTecnologias";
import { PainelDadosPessoais } from "../../shared/formulario-curriculo/PainelDadosPessoais";
import { useHistoricoDoFormulario } from "../../shared/formulario-curriculo/use-historico-do-formulario";
import { useSugestoes } from "../../shared/formulario-curriculo/use-sugestoes";
import { Aviso } from "../../shared/ui/Aviso";
import { Button } from "../../shared/ui/Button";
import { Panel } from "../../shared/ui/Panel";
import { useToast } from "../../shared/ui/use-toast";
import { AvaliarExperienciaModal } from "./AvaliarExperienciaModal";
import {
  chaveDaCertificacao,
  chaveDaExperiencia,
  chaveDaFormacao,
  resumoDaCertificacao,
  resumoDaExperiencia,
  resumoDaFormacao,
} from "./resumos-do-perfil";
import { BlocosDaExperiencia } from "./BlocosDaExperiencia";
import {
  CERTIFICACAO_VAZIA,
  EXPERIENCIA_PERFIL_VAZIA,
  ehLegada,
  experienciaParaIA,
  FORMACAO_VAZIA,
  formularioParaEntrada,
  IDIOMA_VAZIO,
  NIVEIS_CEFR,
  NIVEIS_IDIOMA,
  perfilParaFormulario,
  type FormularioPerfil,
} from "./formulario-perfil";
import { ImportarPerfilModal } from "./ImportarPerfilModal";
import {
  useMigrarExperiencias,
  usePerfilEstruturado,
  useSalvarPerfilEstruturado,
} from "./use-perfil-estruturado";

const TITULO = "Meu perfil";
const DESCRICAO = "Seu currículo mestre: a base usada para adaptar currículos e analisar vagas.";

/** T3 — Currículo mestre (perfil estruturado, JOB-0009). */
export function PerfilPage() {
  const consulta = usePerfilEstruturado();

  if (consulta.isPending) {
    return (
      <>
        <CabecalhoPagina titulo={TITULO} descricao={DESCRICAO} />
        <p role="status">Carregando perfil…</p>
      </>
    );
  }
  if (consulta.isError) {
    return (
      <>
        <CabecalhoPagina titulo={TITULO} descricao={DESCRICAO} />
        <Aviso
          tom="erro"
          acao={<Button onClick={() => consulta.refetch()}>Tentar novamente</Button>}
        >
          Não foi possível carregar o perfil: {consulta.error.message}
        </Aviso>
      </>
    );
  }
  return <FormularioPerfilEstruturado perfilSalvo={consulta.data} />;
}

function FormularioPerfilEstruturado({ perfilSalvo }: { perfilSalvo: PerfilEstruturado | null }) {
  const perfil = usePerfilAtivo();
  const { notificar } = useToast();
  const form = useForm<FormularioPerfil>({ defaultValues: perfilParaFormulario(perfilSalvo) });
  const salvar = useSalvarPerfilEstruturado(perfilSalvo !== null);
  const [importando, setImportando] = useState(false);
  const [experienciaAvaliada, setExperienciaAvaliada] = useState<ExperienciaParaIA | null>(null);
  const [revisarEstimativas, setRevisarEstimativas] = useState(false);
  const historico = useHistoricoDoFormulario(form);
  const chaveDeCartoes = (lista: string) => `jobsync:perfil:cartoes:${perfil}:${lista}`;
  const migrar = useMigrarExperiencias();
  const experiencias = useWatch({ control: form.control, name: "experiencias" });
  const { isDirty } = form.formState;
  // Sem vaga-alvo aqui: a IA só melhora a escrita do texto (JOB-0034).
  const sugestoes = useSugestoes();

  const enviar = form.handleSubmit((valores) =>
    salvar.mutate(formularioParaEntrada(valores, perfil), {
      onSuccess: (salvo) => {
        form.reset(perfilParaFormulario(salvo));
        setRevisarEstimativas(false);
        const incluidas = salvo.tecnologias_incluidas ?? [];
        notificar(
          incluidas.length > 0
            ? `Perfil salvo. Tecnologias incluídas pelas skills: ${incluidas.join(", ")}.`
            : "Perfil salvo.",
          "sucesso",
        );
      },
      onError: (erro) => notificar(erro.message, "erro"),
    }),
  );

  const aplicarRascunho = (rascunho: PerfilEstruturado) => {
    form.reset(perfilParaFormulario(rascunho), { keepDefaultValues: true });
    setRevisarEstimativas(true);
    notificar("Dados importados. Revise e clique em Salvar perfil.");
  };

  const estruturarExperiencias = () =>
    migrar.mutate(undefined, {
      onSuccess: (rascunho) => {
        const atual = form.getValues();
        form.reset(
          { ...atual, experiencias: perfilParaFormulario(rascunho).experiencias },
          { keepDefaultValues: true },
        );
        form.setValue("tecnologias", atual.tecnologias, { shouldDirty: true });
        setRevisarEstimativas(true);
        notificar("Experiências estruturadas. Revise e clique em Salvar perfil.");
      },
      onError: (erro) => notificar(erro.message, "erro"),
    });

  const descartar = () => {
    historico.registrar();
    form.reset(perfilParaFormulario(perfilSalvo));
    setRevisarEstimativas(false);
    notificar("Alterações descartadas.", "info", {
      acao: { rotulo: "Desfazer", aoClicar: historico.desfazer },
    });
  };

  const temExperienciaLegada = (experiencias ?? []).some(ehLegada) && perfilSalvo !== null;

  return (
    <>
      <CabecalhoPagina
        titulo={TITULO}
        descricao={DESCRICAO}
        acoes={
          <>
            {temExperienciaLegada && (
              <Button
                onClick={estruturarExperiencias}
                carregando={migrar.isPending}
                disabled={isDirty}
              >
                {migrar.isPending
                  ? "Estruturando… pode levar até 1 minuto"
                  : "Estruturar experiências"}
              </Button>
            )}
            <Button onClick={() => setImportando(true)}>Importar de PDF</Button>
          </>
        }
      />

      {revisarEstimativas && (
        <Aviso tom="alerta">
          A IA pode ter estimado métricas e contextos nas experiências. Confirme que os números e os
          fatos são verdadeiros antes de salvar.
        </Aviso>
      )}

      {perfilSalvo === null && (
        <Aviso>
          Você ainda não tem um currículo mestre. Preencha os campos abaixo ou importe um PDF para
          começar.
        </Aviso>
      )}

      <AvisoAlteracoesNaoSalvas alterado={isDirty} />
      <form onSubmit={enviar} noValidate className={estilos.secoes}>
        <PainelDadosPessoais
          form={form}
          comContato
          sugerirResumo={sugestoes.secao("PERFIL", "Perfil")}
          recolhivel={{
            chaveDeArmazenamento: chaveDeCartoes("dados"),
            abertoPorPadrao: perfilSalvo === null,
          }}
        />

        <ListaItensCurriculo
          form={form}
          nome="experiencias"
          titulo="Experiências profissionais"
          subtitulo="Arraste pela alça para reordenar. A ordem daqui é a ordem do currículo."
          rotuloItem="Experiência"
          itemVazio={EXPERIENCIA_PERFIL_VAZIA}
          campos={CAMPOS_EXPERIENCIA_PERFIL}
          modo="cartao"
          reordenavel
          limite={LIMITE_DE_ITENS}
          historico={historico}
          resumoDoItem={resumoDaExperiencia}
          ordenarPor={{ rotulo: "período", chave: (e) => chaveDePeriodo(e.periodo) }}
          armazenamento={{ chave: chaveDeCartoes("experiencias"), chaveDoItem: chaveDaExperiencia }}
          complementoItem={(indice) => <BlocosDaExperiencia form={form} indice={indice} />}
          acoesItem={(indice) => (
            <Button
              aria-label={`Avaliar experiência ${indice + 1}`}
              onClick={() =>
                setExperienciaAvaliada(experienciaParaIA(form.getValues(`experiencias.${indice}`)))
              }
            >
              Avaliar
            </Button>
          )}
        />

        <ListaItensCurriculo
          form={form}
          nome="formacoes"
          titulo="Formação acadêmica"
          rotuloItem="Formação"
          subtitulo="Arraste pela alça para reordenar. A ordem daqui é a ordem do currículo."
          itemVazio={FORMACAO_VAZIA}
          campos={[
            { chave: "instituicao", rotulo: "Instituição", obrigatorio: "Informe a instituição." },
            { chave: "curso", rotulo: "Curso", obrigatorio: "Informe o curso." },
            CAMPO_PERIODO_VALIDADO,
          ]}
          modo="cartao"
          reordenavel
          limite={LIMITE_DE_ITENS}
          historico={historico}
          resumoDoItem={resumoDaFormacao}
          ordenarPor={{ rotulo: "período", chave: (f) => chaveDePeriodo(f.periodo) }}
          armazenamento={{ chave: chaveDeCartoes("formacoes"), chaveDoItem: chaveDaFormacao }}
        />

        <ListaItensCurriculo
          form={form}
          nome="certificacoes"
          titulo="Certificações"
          rotuloItem="Certificação"
          subtitulo="Arraste pela alça para reordenar. A ordem daqui é a ordem do currículo."
          itemVazio={CERTIFICACAO_VAZIA}
          campos={[
            { chave: "nome", rotulo: "Nome", obrigatorio: "Informe o nome da certificação." },
            { chave: "instituicao", rotulo: "Instituição" },
            { chave: "ano", rotulo: "Ano", ajuda: "Ex.: 2023.", validar: validarAno },
          ]}
          modo="cartao"
          reordenavel
          limite={LIMITE_DE_ITENS}
          historico={historico}
          resumoDoItem={resumoDaCertificacao}
          ordenarPor={{ rotulo: "ano", chave: (c) => chaveDeAno(c.ano) }}
          armazenamento={{
            chave: chaveDeCartoes("certificacoes"),
            chaveDoItem: chaveDaCertificacao,
          }}
        />

        <ListaItensCurriculo
          form={form}
          nome="idiomas"
          titulo="Idiomas"
          rotuloItem="Idioma"
          subtitulo="Arraste pela alça para reordenar. A ordem daqui é a ordem do currículo."
          itemVazio={IDIOMA_VAZIO}
          campos={[
            { chave: "idioma", rotulo: "Idioma", obrigatorio: "Informe o idioma." },
            { chave: "nivel", rotulo: "Nível", tipoCampo: "select", opcoes: NIVEIS_IDIOMA },
            {
              chave: "nivel_cefr",
              rotulo: "Nível CEFR",
              tipoCampo: "select",
              opcoes: NIVEIS_CEFR,
              ajuda: "Informe só se souber: o sistema não converte o nível em CEFR.",
            },
          ]}
          modo="linha"
          reordenavel
          limite={LIMITE_DE_ITENS}
          historico={historico}
          resumoDoItem={(idioma) => ({ titulo: idioma.idioma })}
        />

        <Controller
          control={form.control}
          name="tecnologias"
          render={({ field }) => (
            <ListaDeTecnologias
              valor={field.value}
              aoMudar={field.onChange}
              historico={historico}
            />
          )}
        />

        <Panel
          titulo="Edição guiada por ATS"
          subtitulo="O que acontece com o texto novo que você aprova ao ajustar o currículo para uma vaga."
        >
          <label>
            <input type="checkbox" {...form.register("gravar_elucidacoes_no_perfil")} /> Gravar no
            meu perfil o conteúdo novo que eu aprovar na edição de um currículo adaptado
          </label>
        </Panel>

        <div className={estilos.rodape}>
          {isDirty && <span className={estilos.pendente}>Alterações não salvas</span>}
          {isDirty && <Button onClick={descartar}>Descartar</Button>}
          <Button type="submit" variante="primary" carregando={salvar.isPending}>
            {salvar.isPending ? "Salvando…" : "Salvar perfil"}
          </Button>
        </div>
      </form>

      <ImportarPerfilModal
        aberto={importando}
        aoFechar={() => setImportando(false)}
        aoImportar={aplicarRascunho}
      />
      <AvaliarExperienciaModal
        experiencia={experienciaAvaliada}
        aoFechar={() => setExperienciaAvaliada(null)}
      />
    </>
  );
}
