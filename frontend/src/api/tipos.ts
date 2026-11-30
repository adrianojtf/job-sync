// Nomes de domínio para os tipos gerados do contrato OpenAPI (schema.d.ts).
import type { components } from "./schema";

type Esquemas = components["schemas"];

export type Perfil = Esquemas["PerfilResponse"];
export type Usuario = Esquemas["UsuarioResponse"];
export type Provedores = Esquemas["ProvedoresResponse"];
export type PerfilEstruturado = Esquemas["PerfilEstruturadoResponse"];
export type PerfilEstruturadoEntrada = Esquemas["PerfilEstruturadoRequest"];
export type LacunasEntrada = Esquemas["LacunasRequest"];
export type Lacuna = Esquemas["LacunaResponse"];
export type Lacunas = Esquemas["LacunasResponse"];
export type ConquistaRascunhoEntrada = Esquemas["ConquistaRascunhoRequest"];
export type ConquistaRascunho = Esquemas["ConquistaRascunhoResponse"];
export type ConquistasParecidas = Esquemas["ConquistasParecidasResponse"];
export type ConquistaPerfil = Esquemas["ConquistaResponse"];
export type AvaliarExperienciaEntrada = Esquemas["AvaliarExperienciaRequest"];
export type ExperienciaParaIA = Esquemas["ExperienciaParaAvaliacaoRequest"];
export type AvaliacaoExperiencia = Esquemas["AvaliacaoExperienciaResponse"];
export type CurriculoSalvo = Esquemas["CurriculoSalvoResponse"];
export type SalvarCurriculoEntrada = Esquemas["CurriculoSalvarRequest"];
export type CurriculoConteudo = Esquemas["CurriculoSalvoConteudoResponse"];
export type AvaliacaoDescricaoVaga = Esquemas["AvaliacaoDescricaoVagaResponse"];
export type IdiomaDetectado = Esquemas["IdiomaDetectadoResponse"];
export type AdaptarCurriculoEntrada = Esquemas["AdaptarCurriculoRequest"];
export type RascunhoAdaptado = Esquemas["RascunhoAdaptadoResponse"];
export type RascunhoCurriculoAdaptado = Esquemas["RascunhoCurriculoAdaptadoSchema"];
export type GerarPdfCurriculoRevisadoEntrada = Esquemas["GerarPdfCurriculoRevisadoRequest"];
export type CurriculoRevisado = Esquemas["CurriculoRevisadoResponse"];
export type SalvarCurriculoAdaptadoEntrada = Esquemas["CurriculoAdaptadoSalvarRequest"];
export type AtualizarCurriculoAdaptadoEntrada = Esquemas["CurriculoAdaptadoAtualizarRequest"];
export type CurriculoAdaptadoPdf = Esquemas["CurriculoAdaptadoPdfResponse"];
export type CurriculoAdaptado = Esquemas["CurriculoAdaptadoResponse"];
export type CurriculoAdaptadoResumo = Esquemas["CurriculoAdaptadoResumoResponse"];
export type ContextoVaga = Esquemas["ContextoVagaSchema"];
export type AnaliseVaga = Esquemas["AnaliseVagaSchema"];
export type SugerirAjusteSecaoEntrada = Esquemas["SugerirAjusteSecaoRequest"];
export type SugestaoSecao = Esquemas["SugerirAjusteSecaoResponse"];
export type SugerirAjusteExperienciaEntrada = Esquemas["SugerirAjusteExperienciaRequest"];
export type SugestaoExperiencia = Esquemas["SugerirAjusteExperienciaResponse"];
export type ExperienciaAdaptada = Esquemas["ExperienciaAdaptadaSchema"];
export type SugerirAjusteExperienciaAdaptadaEntrada =
  Esquemas["SugerirAjusteExperienciaAdaptadaRequest"];
export type SugestaoExperienciaAdaptada = Esquemas["SugerirAjusteExperienciaAdaptadaResponse"];
export type PedidoRefino = Esquemas["PedidoRefinoSchema"];
export type FocoRefino = Esquemas["FocoRefino"];
export type AjusteTecnologia = Esquemas["AjusteTecnologiaSchema"];
export type AnalisarAtsEntrada = Esquemas["AnalisarAtsRequest"];
export type AnaliseAts = Esquemas["AnalisarAtsResponse"];
export type GerarCartaEntrada = Esquemas["GerarCartaApresentacaoRequest"];
export type CartaApresentacao = Esquemas["CartaApresentacaoResponse"];
export type Vaga = Esquemas["VagaResponse"];
export type CapturarVagaEntrada = Esquemas["VagaCapturarRequest"];
/** Rascunho dos dados da vaga lidos de um link ou de um texto (JOB-0047). */
export type DadosVaga = Esquemas["DadosVagaResponse"];
export type ExtracaoVagaEntrada = Esquemas["ExtracaoVagaRequest"];
export type DescobrirVagasEntrada = Esquemas["DescobrirVagasRequest"];
export type VagaDescoberta = Esquemas["VagaDescobertaResponse"];
export type CandidatarVagaExternaEntrada = Esquemas["CandidatarVagaExternaRequest"];
export type CandidaturaExterna = Esquemas["CandidatarVagaExternaResponse"];
export type Candidatura = Esquemas["CandidaturaResponse"];
export type CandidaturasPorStatus = Esquemas["CandidaturasListagemResponse"];
export type CriarCandidaturaEntrada = Esquemas["CandidaturaCriarRequest"];
export type ConfirmarCandidaturaEntrada = Esquemas["CandidaturaConfirmarRequest"];
export type TokenCaptura = Esquemas["TokenCapturaResponse"];
export type Problema = Esquemas["ProblemaResponse"];

export type StatusCandidatura = "APLICADO" | "ENTREVISTA" | "OFERTA" | "REJEITADO";
/** Requisito apontado pelo ATS com o destino do conteúdo que o resolve (JOB-0049). */
export type AchadoAts = Esquemas["AchadoAtsResponse"];
export type ElucidacaoEntrada = Esquemas["ElucidacaoRequest"];
export type RedigirElucidacaoEntrada = Esquemas["RedigirElucidacaoRequest"];
export type PerguntaDeElucidacao = Esquemas["PerguntaDeElucidacaoResponse"];
export type ItemElucidado = Esquemas["ItemElucidadoResponse"];
export type ItemElucidadoAprovado = Esquemas["ItemElucidadoAprovadoRequest"];
