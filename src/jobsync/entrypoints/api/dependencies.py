"""Dependências FastAPI (Depends) para repositórios e services."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Request

from jobsync.ats_score import CalcularAtsScore
from jobsync.candidatura.domain.candidatura_repository import CandidaturaRepository
from jobsync.candidatura.service_layer.confirmar_candidatura_ajustada import (
    ConfirmarCandidaturaAjustada,
)
from jobsync.candidatura.service_layer.criar_candidatura import CriarCandidatura
from jobsync.candidatura.service_layer.listar_candidaturas_por_status import (
    ListarCandidaturasPorStatus,
)
from jobsync.candidatura.service_layer.mover_candidatura import MoverCandidatura
from jobsync.curriculo.adapters.ajustador_experiencia_openai_client import (
    AjustadorExperienciaOpenAIClient,
)
from jobsync.curriculo.adapters.ajustador_texto_client import AjustadorTextoClient
from jobsync.curriculo.adapters.extrator_curriculo_client import ExtratorCurriculoClient
from jobsync.curriculo.adapters.avaliador_coerencia_jev_client import AvaliadorCoerenciaJevClient
from jobsync.curriculo.adapters.avaliador_experiencia_jev_client import (
    AvaliadorExperienciaJevClient,
)
from jobsync.curriculo.adapters.gerador_pdf_client import GeradorPdfClient
from jobsync.curriculo.adapters.identificador_lacunas_openai_client import IdentificadorLacunasOpenAIClient
from jobsync.curriculo.adapters.gerador_de_perguntas_de_elucidacao_openai_client import (
    GeradorDePerguntasDeElucidacaoOpenAIClient,
)
from jobsync.curriculo.adapters.encaixador_de_skill_openai_client import EncaixadorDeSkillOpenAIClient
from jobsync.curriculo.adapters.redator_conquista_openai_client import RedatorConquistaOpenAIClient
from jobsync.curriculo.adapters.melhorador_de_item_openai_client import MelhoradorDeItemOpenAIClient
from jobsync.curriculo.adapters.redator_de_elucidacao_openai_client import RedatorDeElucidacaoOpenAIClient
from jobsync.curriculo.adapters.identificador_equivalencias_openai_client import (
    IdentificadorEquivalenciasOpenAIClient,
)
from jobsync.curriculo.adapters.gerar_sugestoes_ats_client import (
    LIMIAR_LOTES_PADRAO,
    TAMANHO_LOTE_PADRAO,
    GerarSugestoesAtsClient,
)
from jobsync.curriculo.adapters.melhorador_texto_curriculo_openai_client import (
    MelhoradorTextoCurriculoOpenAIClient,
)
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga import (
    AdaptarCurriculoParaVaga,
)
from jobsync.curriculo.service_layer.analisar_ats_vaga import AnalisarAtsVaga
from jobsync.curriculo.service_layer.auditar_curriculo_adaptado import AuditarCurriculoAdaptado
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import (
    AvaliacaoCoerenciaIndisponivel,
    AvaliarCoerenciaCurriculoAdaptado,
)
from jobsync.curriculo.service_layer.avaliar_experiencia import AvaliarExperiencia
from jobsync.curriculo.service_layer.identificar_lacunas_da_vaga import IdentificarLacunasDaVaga
from jobsync.curriculo.service_layer.gerar_perguntas_de_completude import GerarPerguntasDeCompletude
from jobsync.curriculo.service_layer.gerar_perguntas_de_elucidacao import GerarPerguntasDeElucidacao
from jobsync.curriculo.service_layer.propor_encaixe_de_skill import ProporEncaixeDeSkill
from jobsync.curriculo.service_layer.redigir_conquista_de_lacuna import RedigirConquistaDeLacuna
from jobsync.curriculo.service_layer.redigir_elucidacao import RedigirElucidacao
from jobsync.curriculo.service_layer.sugerir_texto_de_item import SugerirTextoDeItem
from jobsync.curriculo.service_layer.gerar_pdf_curriculo_revisado import (
    GerarPdfCurriculoRevisado,
)
from jobsync.curriculo.service_layer.sugerir_ajuste_experiencia import SugerirAjusteExperiencia
from jobsync.curriculo.service_layer.sugerir_ajuste_experiencia_adaptada import (
    SugerirAjusteExperienciaAdaptada,
)
from jobsync.curriculo.service_layer.sugerir_ajuste_secao_curriculo import (
    SugerirAjusteSecaoCurriculo,
)
from jobsync.curriculo.service_layer.gerar_carta_apresentacao.service import GerarCartaApresentacao
from jobsync.curriculo.adapters.gerar_carta_apresentacao_client import GerarCartaApresentacaoClient
from jobsync.curriculo_adaptado.domain.curriculo_adaptado_repository import (
    CurriculoAdaptadoRepository,
)
from jobsync.curriculo_adaptado.service_layer.atualizar_curriculo_adaptado import (
    AtualizarCurriculoAdaptado,
)
from jobsync.curriculo_adaptado.service_layer.buscar_curriculo_adaptado import (
    BuscarCurriculoAdaptado,
)
from jobsync.curriculo_adaptado.service_layer.listar_curriculos_adaptados import (
    ListarCurriculosAdaptados,
)
from jobsync.curriculo_adaptado.service_layer.salvar_curriculo_adaptado import (
    SalvarCurriculoAdaptado,
)
from jobsync.curriculo_salvo.domain.curriculo_salvo_repository import (
    CurriculoSalvoRepository,
)
from jobsync.curriculo_salvo.service_layer.salvar_curriculo import SalvarCurriculo
from jobsync.curriculo_salvo.service_layer.listar_curriculos_salvos.service import ListarCurriculosSalvos
from jobsync.curriculo_salvo.service_layer.remover_curriculo_salvo.service import RemoverCurriculoSalvo
from jobsync.autenticacao.domain.exceptions import NaoAutenticado
from jobsync.autenticacao.domain.usuario import Usuario
from jobsync.entrypoints.api.curriculo_pre_montado import PerfilDeOrigemDoPerfilEstruturado
from jobsync.entrypoints.autenticacao_servicos import ServicosAutenticacao
from jobsync.entrypoints.dependencies import (
    obter_servicos_autenticacao,
    obter_repositorio_candidatura,
    obter_repositorio_curriculo_adaptado,
    obter_repositorio_curriculo_salvo,
    obter_repositorio_perfil,
    obter_repositorio_perfil_estruturado,
    obter_repositorio_token,
    obter_repositorio_vaga,
)
from jobsync.perfil.domain.perfil_repository import PerfilRepository
from jobsync.perfil.service_layer.entrar_ou_criar_perfil import EntrarOuCriarPerfil
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil import AplicarAdicaoDeSkillNoPerfil
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil import AplicarCompletudeNoPerfil
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil import AplicarElucidacaoNoPerfil
from jobsync.perfil_estruturado.service_layer.adicionar_conquista_a_experiencia import (
    AdicionarConquistaAExperiencia,
)
from jobsync.perfil_estruturado.service_layer.buscar_perfil_estruturado.service import BuscarPerfilEstruturado
from jobsync.perfil_estruturado.adapters.completador_blocos_experiencia_openai_client import (
    CompletadorBlocosExperienciaOpenAIClient,
)
from jobsync.perfil_estruturado.domain.estruturar_experiencia_service import EstruturarExperienciaService
from jobsync.perfil_estruturado.service_layer.importar_perfil_de_pdf.service import ImportarPerfilDePdf
from jobsync.perfil_estruturado.service_layer.migrar_experiencias_do_perfil import MigrarExperienciasDoPerfil
from jobsync.perfil_estruturado.adapters.extrator_perfil_estruturado_client import ExtratorPerfilEstruturadoClient
from jobsync.perfil_estruturado.service_layer.salvar_perfil_estruturado.service import SalvarPerfilEstruturado
from jobsync.perfil_estruturado.service_layer.verificar_conquistas_parecidas import VerificarConquistasParecidas
from jobsync.ats_score.adapters import AvaliadorDeEvidenciaJevClient
from jobsync.vaga.adapters.analisador_de_vaga_com_cache import (
    MAXIMO_PADRAO_DE_VAGAS,
    VALIDADE_PADRAO_S,
    AnalisadorDeVagaComCache,
)
from jobsync.vaga.adapters.job_description_analyzer_client import (
    JobDescriptionAnalyzerClient,
)
from jobsync.vaga.adapters.avaliador_descricao_vaga_jev_client import (
    AvaliadorDescricaoVagaJevClient,
)
from jobsync.vaga.adapters.classificador_de_importancia_jev_client import (
    ClassificadorDeImportanciaJevClient,
)
from jobsync.vaga.adapters.detector_de_idioma_jev_client import DetectorDeIdiomaJevClient
from jobsync.vaga.service_layer.detectar_idioma_da_vaga import DetectarIdiomaDaVaga
from jobsync.vaga.service_layer.pre_analisar_vaga import PreAnalisarVaga
from jobsync.vaga.adapters.extrator_dados_vaga_ia_client import ExtratorDadosVagaIaClient
from jobsync.vaga.adapters.leitor_vaga_generico_client import LeitorVagaGenericoClient
from jobsync.vaga.adapters.leitor_vaga_linkedin_client import LeitorVagaLinkedInClient
from jobsync.vaga.adapters.limitador_leitura_vaga_em_memoria import LimitadorLeituraVagaEmMemoria
from jobsync.vaga.domain.limitador_leitura_vaga_port import LimitadorLeituraVagaPort
from jobsync.vaga.domain.link_vaga import FonteVaga
from jobsync.vaga.domain.vaga_repository import VagaRepository
from jobsync.entrypoints.leitura_vaga_config import (
    ConfiguracaoLeituraVaga,
    configuracao_leitura_vaga_do_ambiente,
)
from jobsync.shared_kernel.adapters.cliente_http_seguro import ClienteHttpSeguro
from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.shared_kernel.adapters.variaveis_de_ambiente import ler_decimal_positivo, ler_inteiro
from jobsync.token_captura.domain.token_captura_repository import TokenCapturaRepository
from jobsync.token_captura.service_layer.criar_token_captura import CriarTokenCaptura
from jobsync.vaga.adapters.vaga_repository_impl import VagaRepositoryImpl
from jobsync.vaga.service_layer.analisar_vaga_capturada import AnalisarVagaCapturada
from jobsync.vaga.service_layer.capturar_vaga import CapturarVaga
from jobsync.vaga.service_layer.excluir_vaga_capturada import ExcluirVagaCapturada
from jobsync.vaga.service_layer.obter_analise_da_vaga import ObterAnaliseDaVaga
from jobsync.vaga.service_layer.extrair_dados_vaga import ExtrairDadosVaga
from jobsync.vaga.service_layer.avaliar_descricao_vaga import AvaliarDescricaoVaga
from jobsync.vaga.service_layer.listar_vagas_capturadas import ListarVagasCapturadas
from jobsync.vaga_externa.adapters.buscador_adzuna_client import BuscadorAdzunaClient
from jobsync.vaga_externa.adapters.buscador_arbeitnow_client import (
    BuscadorArbeitnowClient,
)
from jobsync.vaga_externa.adapters.buscador_google_custom_search_client import (
    BuscadorGoogleCustomSearchClient,
)
from jobsync.vaga_externa.adapters.buscador_remoteok_client import BuscadorRemoteOkClient
from jobsync.vaga_externa.adapters.buscador_wwr_client import BuscadorWeWorkRemotelyClient
from jobsync.vaga_externa.adapters.extrator_texto_pagina_client import (
    ExtratorTextoPaginaClient,
)
from jobsync.vaga_externa.domain.buscador_vagas_externo_port import BuscadorVagasExternoPort
from jobsync.vaga_externa.service_layer.candidatar_na_vaga_externa import (
    CandidatarNaVagaExterna,
)
from jobsync.vaga_externa.service_layer.descobrir_vagas_com_match import (
    DescobrirVagasComMatch,
)

ServicosAutenticacaoDep = Annotated[ServicosAutenticacao, Depends(obter_servicos_autenticacao)]


def obter_usuario_autenticado(request: Request, servicos: ServicosAutenticacaoDep) -> Usuario:
    """Resolve o usuário pelo cookie de sessão; sem sessão válida, responde 401."""
    token = request.cookies.get(servicos.http.nome_cookie_sessao)
    usuario = servicos.resolver_sessao.executar(token)
    if usuario is None:
        raise NaoAutenticado("Sessão ausente ou expirada.")
    return usuario


UsuarioAutenticadoDep = Annotated[Usuario, Depends(obter_usuario_autenticado)]

RepositorioVagaDep = Annotated[VagaRepository, Depends(obter_repositorio_vaga)]
RepositorioCandidaturaDep = Annotated[
    CandidaturaRepository, Depends(obter_repositorio_candidatura)
]
RepositorioCurriculoSalvoDep = Annotated[
    CurriculoSalvoRepository, Depends(obter_repositorio_curriculo_salvo)
]
RepositorioCurriculoAdaptadoDep = Annotated[
    CurriculoAdaptadoRepository, Depends(obter_repositorio_curriculo_adaptado)
]
RepositorioPerfilDep = Annotated[PerfilRepository, Depends(obter_repositorio_perfil)]
RepositorioPerfilEstruturadoDep = Annotated[
    PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
]
RepositorioTokenDep = Annotated[TokenCapturaRepository, Depends(obter_repositorio_token)]


def obter_service_salvar_curriculo(
    repositorio: Annotated[
        CurriculoSalvoRepository, Depends(obter_repositorio_curriculo_salvo)
    ],
) -> SalvarCurriculo:
    return SalvarCurriculo(_repositorio_curriculo_salvo=repositorio)


ServiceSalvarCurriculoDep = Annotated[
    SalvarCurriculo, Depends(obter_service_salvar_curriculo)
]


def obter_service_salvar_curriculo_adaptado(
    repositorio: RepositorioCurriculoAdaptadoDep,
) -> SalvarCurriculoAdaptado:
    return SalvarCurriculoAdaptado(repositorio, GeradorPdfClient())


ServiceSalvarCurriculoAdaptadoDep = Annotated[
    SalvarCurriculoAdaptado, Depends(obter_service_salvar_curriculo_adaptado)
]


def obter_service_atualizar_curriculo_adaptado(
    repositorio: RepositorioCurriculoAdaptadoDep,
    repositorio_curriculo_salvo: RepositorioCurriculoSalvoDep,
) -> AtualizarCurriculoAdaptado:
    return AtualizarCurriculoAdaptado(
        repositorio, GeradorPdfClient(), repositorio_curriculo_salvo=repositorio_curriculo_salvo
    )


ServiceAtualizarCurriculoAdaptadoDep = Annotated[
    AtualizarCurriculoAdaptado, Depends(obter_service_atualizar_curriculo_adaptado)
]


def obter_service_buscar_curriculo_adaptado(
    repositorio: RepositorioCurriculoAdaptadoDep,
) -> BuscarCurriculoAdaptado:
    return BuscarCurriculoAdaptado(repositorio)


ServiceBuscarCurriculoAdaptadoDep = Annotated[
    BuscarCurriculoAdaptado, Depends(obter_service_buscar_curriculo_adaptado)
]


def obter_service_listar_curriculos_adaptados(
    repositorio: RepositorioCurriculoAdaptadoDep,
) -> ListarCurriculosAdaptados:
    return ListarCurriculosAdaptados(repositorio)


ServiceListarCurriculosAdaptadosDep = Annotated[
    ListarCurriculosAdaptados, Depends(obter_service_listar_curriculos_adaptados)
]


@lru_cache(maxsize=1)
def obter_cliente_openai() -> ClienteOpenAI:
    """Cliente OpenAI único por processo (o SDK é thread-safe). Sem chave, não guarda nada e levanta `ValueError`."""
    return ClienteOpenAI()


@lru_cache(maxsize=1)
def obter_executor_de_tarefas() -> ExecutorDeTarefasEmThreads:
    """Executor único por processo: o teto de chamadas de IA simultâneas vale entre todas as requisições."""
    return ExecutorDeTarefasEmThreads.do_ambiente()


@lru_cache(maxsize=1)
def obter_cliente_jev() -> ClienteJev:
    """Cliente Jev único por processo (o `TypeSafeClient` pode ser compartilhado entre threads)."""
    return ClienteJev()


def _obter_avaliadores_jev():
    """Instancia os avaliadores Jev, ou `None` se o provedor não estiver configurado."""
    try:
        cliente_jev = obter_cliente_jev()
    except (RuntimeError, ValueError):
        return None, None
    return (
        AvaliadorDescricaoVagaJevClient(cliente_jev=cliente_jev),
        AvaliadorExperienciaJevClient(cliente_jev=cliente_jev),
    )


def _obter_calcular_ats_score() -> CalcularAtsScore:
    """Cálculo do ATS; o Jev avalia a evidência por significado quando está configurado."""
    try:
        avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=obter_cliente_jev())
    except (RuntimeError, ValueError):
        avaliador = None
    return CalcularAtsScore(avaliador_de_evidencia=avaliador)


@lru_cache(maxsize=1)
def _obter_analisador_de_vaga() -> AnalisadorDeVagaComCache:
    """Analisador de vaga único por processo, com cache; o Jev classifica a importância quando configurado."""
    try:
        classificador = ClassificadorDeImportanciaJevClient(cliente_jev=obter_cliente_jev())
    except (RuntimeError, ValueError):
        classificador = None
    return AnalisadorDeVagaComCache(
        JobDescriptionAnalyzerClient(cliente_openai=obter_cliente_openai(), classificador=classificador),
        validade_s=ler_decimal_positivo(os.environ, "JOBSYNC_CACHE_ANALISE_VAGA_TTL_S", padrao=VALIDADE_PADRAO_S),
        maximo=ler_inteiro(os.environ, "JOBSYNC_CACHE_ANALISE_VAGA_MAX", padrao=MAXIMO_PADRAO_DE_VAGAS),
    )


def obter_service_adaptar_curriculo() -> AdaptarCurriculoParaVaga:
    """Monta o caso de uso de adaptação de currículo com adapters concretos."""
    avaliador_vaga, avaliador_experiencia = _obter_avaliadores_jev()
    return AdaptarCurriculoParaVaga(
        extrator=ExtratorCurriculoClient(cliente_openai=obter_cliente_openai()),
        analisador_vaga=_obter_analisador_de_vaga(),
        ajustador_texto=AjustadorTextoClient(cliente_openai=obter_cliente_openai()),
        avaliador_descricao_vaga=avaliador_vaga,
        ajustador_experiencia=AjustadorExperienciaOpenAIClient(cliente_openai=obter_cliente_openai()),
        avaliador_experiencia=avaliador_experiencia,
        identificador_equivalencias=IdentificadorEquivalenciasOpenAIClient(cliente_openai=obter_cliente_openai()),
        executor=obter_executor_de_tarefas(),
    )


ServiceAdaptarCurriculoDep = Annotated[
    AdaptarCurriculoParaVaga, Depends(obter_service_adaptar_curriculo)
]


def obter_service_identificar_lacunas_da_vaga() -> IdentificarLacunasDaVaga:
    """Monta o caso de uso que aponta os temas da vaga sem sustentação no perfil (JOB-0043)."""
    return IdentificarLacunasDaVaga(identificador=IdentificadorLacunasOpenAIClient())


ServiceIdentificarLacunasDaVagaDep = Annotated[
    IdentificarLacunasDaVaga, Depends(obter_service_identificar_lacunas_da_vaga)
]


def obter_service_redigir_conquista_de_lacuna() -> RedigirConquistaDeLacuna:
    """Monta o caso de uso que redige a conquista de uma lacuna respondida (JOB-0043)."""
    return RedigirConquistaDeLacuna(redator=RedatorConquistaOpenAIClient())


ServiceRedigirConquistaDeLacunaDep = Annotated[
    RedigirConquistaDeLacuna, Depends(obter_service_redigir_conquista_de_lacuna)
]


def obter_service_gerar_perguntas_de_elucidacao() -> GerarPerguntasDeElucidacao:
    """Monta o caso de uso que pergunta ao candidato o que falta para resolver um achado do ATS (JOB-0049)."""
    return GerarPerguntasDeElucidacao(gerador=GeradorDePerguntasDeElucidacaoOpenAIClient())


ServiceGerarPerguntasDeElucidacaoDep = Annotated[
    GerarPerguntasDeElucidacao, Depends(obter_service_gerar_perguntas_de_elucidacao)
]


def obter_service_redigir_elucidacao() -> RedigirElucidacao:
    """Monta o caso de uso que redige os itens do currículo a partir das respostas do candidato (JOB-0049)."""
    return RedigirElucidacao(redator=RedatorDeElucidacaoOpenAIClient())


ServiceRedigirElucidacaoDep = Annotated[RedigirElucidacao, Depends(obter_service_redigir_elucidacao)]


def obter_service_sugerir_texto_de_item() -> SugerirTextoDeItem:
    """Monta o caso de uso que melhora o texto de uma responsabilidade ou conquista do candidato."""
    return SugerirTextoDeItem(melhorador=MelhoradorDeItemOpenAIClient())


ServiceSugerirTextoDeItemDep = Annotated[SugerirTextoDeItem, Depends(obter_service_sugerir_texto_de_item)]


def obter_service_propor_encaixe_de_skill() -> ProporEncaixeDeSkill:
    """Monta o caso de uso que propõe onde uma skill do ATS cabe nas responsabilidades (JOB-0050)."""
    return ProporEncaixeDeSkill(encaixador=EncaixadorDeSkillOpenAIClient())


ServiceProporEncaixeDeSkillDep = Annotated[ProporEncaixeDeSkill, Depends(obter_service_propor_encaixe_de_skill)]


def obter_service_gerar_pdf_curriculo_revisado() -> GerarPdfCurriculoRevisado:
    """Monta o caso de uso que gera o PDF a partir do rascunho revisado."""
    return GerarPdfCurriculoRevisado(gerador_pdf=GeradorPdfClient())


ServiceGerarPdfCurriculoRevisadoDep = Annotated[
    GerarPdfCurriculoRevisado, Depends(obter_service_gerar_pdf_curriculo_revisado)
]


def obter_service_sugerir_ajuste_secao_curriculo() -> SugerirAjusteSecaoCurriculo:
    """Monta o caso de uso de sugestão de IA para uma seção de texto."""
    return SugerirAjusteSecaoCurriculo(
        ajustador_texto=AjustadorTextoClient(),
        melhorador=MelhoradorTextoCurriculoOpenAIClient(),
    )


ServiceSugerirAjusteSecaoCurriculoDep = Annotated[
    SugerirAjusteSecaoCurriculo, Depends(obter_service_sugerir_ajuste_secao_curriculo)
]


def obter_service_sugerir_ajuste_experiencia() -> SugerirAjusteExperiencia:
    """Monta o caso de uso de sugestão de IA para uma experiência do perfil (sem vaga)."""
    return SugerirAjusteExperiencia(melhorador=MelhoradorTextoCurriculoOpenAIClient())


ServiceSugerirAjusteExperienciaDep = Annotated[
    SugerirAjusteExperiencia, Depends(obter_service_sugerir_ajuste_experiencia)
]


def obter_service_sugerir_ajuste_experiencia_adaptada() -> SugerirAjusteExperienciaAdaptada:
    """Monta o caso de uso de sugestão de IA para uma experiência adaptada (com vaga)."""
    return SugerirAjusteExperienciaAdaptada(ajustador_experiencia=AjustadorExperienciaOpenAIClient())


ServiceSugerirAjusteExperienciaAdaptadaDep = Annotated[
    SugerirAjusteExperienciaAdaptada, Depends(obter_service_sugerir_ajuste_experiencia_adaptada)
]


def obter_service_analisar_ats_vaga() -> AnalisarAtsVaga:
    """Monta o caso de uso de análise ATS com adapters concretos."""
    return AnalisarAtsVaga(
        extrator=ExtratorCurriculoClient(cliente_openai=obter_cliente_openai()),
        analisador_vaga=_obter_analisador_de_vaga(),
        calcular_ats_score=_obter_calcular_ats_score(),
        gerador_sugestoes=GerarSugestoesAtsClient(
            cliente_openai=obter_cliente_openai(),
            executor=obter_executor_de_tarefas(),
            tamanho_lote=ler_inteiro(
                os.environ, "ATS_SUGESTOES_TAMANHO_LOTE", padrao=TAMANHO_LOTE_PADRAO, minimo=0
            ),
            limiar_lotes=ler_inteiro(os.environ, "ATS_SUGESTOES_LIMIAR_LOTES", padrao=LIMIAR_LOTES_PADRAO),
        ),
    )


ServiceAnalisarAtsVagaDep = Annotated[
    AnalisarAtsVaga, Depends(obter_service_analisar_ats_vaga)
]


def obter_service_avaliar_descricao_vaga() -> AvaliarDescricaoVaga:
    """Monta o caso de uso de avaliação de descrição usando Jev."""
    return AvaliarDescricaoVaga(
        avaliador=AvaliadorDescricaoVagaJevClient(cliente_jev=obter_cliente_jev())
    )


ServiceAvaliarDescricaoVagaDep = Annotated[
    AvaliarDescricaoVaga, Depends(obter_service_avaliar_descricao_vaga)
]


def obter_service_detectar_idioma_da_vaga() -> DetectarIdiomaDaVaga:
    """Monta o caso de uso de detecção de idioma; sem o Jev configurado, valerá o idioma padrão."""
    try:
        detector = DetectorDeIdiomaJevClient(cliente_jev=obter_cliente_jev())
    except (RuntimeError, ValueError):
        detector = None
    return DetectarIdiomaDaVaga(detector=detector)


ServiceDetectarIdiomaDaVagaDep = Annotated[
    DetectarIdiomaDaVaga, Depends(obter_service_detectar_idioma_da_vaga)
]


def obter_service_avaliar_experiencia() -> AvaliarExperiencia:
    """Monta o caso de uso de avaliação de experiência usando Jev."""
    return AvaliarExperiencia(
        avaliador=AvaliadorExperienciaJevClient(cliente_jev=obter_cliente_jev())
    )


ServiceAvaliarExperienciaDep = Annotated[
    AvaliarExperiencia, Depends(obter_service_avaliar_experiencia)
]


def obter_service_avaliar_coerencia(
    repositorio: Annotated[PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)],
) -> AvaliarCoerenciaCurriculoAdaptado:
    """Monta o caso de uso de avaliação de coerência do rascunho; sem o Jev configurado, a rota responde 502."""
    try:
        cliente_jev = obter_cliente_jev()
    except (RuntimeError, ValueError) as erro:
        raise AvaliacaoCoerenciaIndisponivel() from erro
    return AvaliarCoerenciaCurriculoAdaptado(
        avaliador=AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev),
        perfis=PerfilDeOrigemDoPerfilEstruturado(repositorio),
        executor=obter_executor_de_tarefas(),
    )


ServiceAvaliarCoerenciaDep = Annotated[
    AvaliarCoerenciaCurriculoAdaptado, Depends(obter_service_avaliar_coerencia)
]


def obter_service_auditar_curriculo(
    repositorio: Annotated[PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)],
) -> AuditarCurriculoAdaptado:
    """Monta a auditoria do rascunho em edição: local, sem IA e sem chave de provedor."""
    return AuditarCurriculoAdaptado(perfis=PerfilDeOrigemDoPerfilEstruturado(repositorio))


ServiceAuditarCurriculoDep = Annotated[AuditarCurriculoAdaptado, Depends(obter_service_auditar_curriculo)]


def obter_service_gerar_perguntas_de_completude(
    repositorio: Annotated[PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)],
) -> GerarPerguntasDeCompletude:
    """Monta as perguntas de completude: locais, sem IA e sem chave de provedor."""
    return GerarPerguntasDeCompletude(perfis=PerfilDeOrigemDoPerfilEstruturado(repositorio))


ServiceGerarPerguntasDeCompletudeDep = Annotated[
    GerarPerguntasDeCompletude, Depends(obter_service_gerar_perguntas_de_completude)
]


def obter_service_capturar_vaga(
    repositorio: Annotated[VagaRepository, Depends(obter_repositorio_vaga)],
) -> CapturarVaga:
    return CapturarVaga(_repositorio_vaga=repositorio)


ServiceCapturarVagaDep = Annotated[CapturarVaga, Depends(obter_service_capturar_vaga)]


def obter_service_analisar_vaga_capturada(
    repositorio: Annotated[VagaRepositoryImpl, Depends(obter_repositorio_vaga)],
) -> AnalisarVagaCapturada:
    return AnalisarVagaCapturada(repositorio=repositorio, analisador=_obter_analisador_de_vaga())


ServiceAnalisarVagaCapturadaDep = Annotated[
    AnalisarVagaCapturada, Depends(obter_service_analisar_vaga_capturada)
]


def obter_service_obter_analise_da_vaga(
    repositorio: Annotated[VagaRepositoryImpl, Depends(obter_repositorio_vaga)],
) -> ObterAnaliseDaVaga:
    return ObterAnaliseDaVaga(repositorio=repositorio)


ServiceObterAnaliseDaVagaDep = Annotated[
    ObterAnaliseDaVaga, Depends(obter_service_obter_analise_da_vaga)
]


def obter_service_excluir_vaga_capturada(
    repositorio: Annotated[VagaRepositoryImpl, Depends(obter_repositorio_vaga)],
) -> ExcluirVagaCapturada:
    return ExcluirVagaCapturada(repositorio=repositorio)


ServiceExcluirVagaCapturadaDep = Annotated[
    ExcluirVagaCapturada, Depends(obter_service_excluir_vaga_capturada)
]


@lru_cache(maxsize=1)
def obter_configuracao_leitura_vaga() -> ConfiguracaoLeituraVaga:
    """Configuração da leitura de vagas por link, lida do ambiente na primeira necessidade."""
    return configuracao_leitura_vaga_do_ambiente(os.environ)


@lru_cache(maxsize=1)
def obter_limitador_leitura_vaga() -> LimitadorLeituraVagaEmMemoria:
    """Limitador único por processo: ele precisa lembrar das leituras entre as requisições."""
    configuracao = obter_configuracao_leitura_vaga()
    return LimitadorLeituraVagaEmMemoria(
        limite_por_minuto=configuracao.limite_por_minuto,
        limite_por_dia=configuracao.limite_por_dia,
    )


@lru_cache(maxsize=1)
def obter_limitador_pre_analise_vaga() -> LimitadorLeituraVagaEmMemoria:
    """Limitador próprio da pré-análise (cada uma custa uma chamada de IA), com os limites da leitura de vaga."""
    configuracao = obter_configuracao_leitura_vaga()
    return LimitadorLeituraVagaEmMemoria(
        limite_por_minuto=configuracao.limite_por_minuto,
        limite_por_dia=configuracao.limite_por_dia,
    )


LimitadorPreAnaliseVagaDep = Annotated[LimitadorLeituraVagaPort, Depends(obter_limitador_pre_analise_vaga)]


def obter_service_pre_analisar_vaga() -> PreAnalisarVaga:
    """Monta o caso de uso que aquece o cache da análise da vaga, com o mesmo analisador da adaptação."""
    return PreAnalisarVaga(analisador=_obter_analisador_de_vaga())


ServicePreAnalisarVagaDep = Annotated[PreAnalisarVaga, Depends(obter_service_pre_analisar_vaga)]


def obter_service_extrair_dados_vaga() -> ExtrairDadosVaga:
    """Monta o caso de uso que lê os dados de uma vaga a partir do link ou do texto."""
    configuracao = obter_configuracao_leitura_vaga()
    cliente_http = ClienteHttpSeguro(timeout_segundos=configuracao.timeout_segundos)
    extrator_texto = ExtratorDadosVagaIaClient()
    return ExtrairDadosVaga(
        leitores={
            FonteVaga.LINKEDIN: LeitorVagaLinkedInClient(cliente_http=cliente_http),
            FonteVaga.OUTRA: LeitorVagaGenericoClient(cliente_http=cliente_http, extrator_texto=extrator_texto),
        },
        extrator_texto=extrator_texto,
        limitador=obter_limitador_leitura_vaga(),
        linkedin_habilitado=configuracao.linkedin_habilitado,
    )


ServiceExtrairDadosVagaDep = Annotated[ExtrairDadosVaga, Depends(obter_service_extrair_dados_vaga)]


def obter_service_listar_vagas_capturadas(
    repositorio: Annotated[VagaRepository, Depends(obter_repositorio_vaga)],
) -> ListarVagasCapturadas:
    return ListarVagasCapturadas(_repositorio_vaga=repositorio)


ServiceListarVagasCapturadasDep = Annotated[
    ListarVagasCapturadas, Depends(obter_service_listar_vagas_capturadas)
]


def _obter_buscadores_vagas_externo() -> tuple[BuscadorVagasExternoPort, ...]:
    buscadores: list[BuscadorVagasExternoPort] = [
        BuscadorRemoteOkClient(),
        BuscadorWeWorkRemotelyClient(),
        BuscadorArbeitnowClient(),
    ]

    adzuna_app_id = os.getenv("ADZUNA_APP_ID")
    adzuna_app_key = os.getenv("ADZUNA_APP_KEY")
    if adzuna_app_id and adzuna_app_key:
        buscadores.append(
            BuscadorAdzunaClient(app_id=adzuna_app_id, app_key=adzuna_app_key)
        )

    google_api_key = os.getenv("GOOGLE_CSE_API_KEY")
    google_cse_id = os.getenv("GOOGLE_CSE_ID")
    if google_api_key and google_cse_id:
        buscadores.append(
            BuscadorGoogleCustomSearchClient(
                api_key=google_api_key,
                search_engine_id=google_cse_id,
                extrator_texto_pagina=ExtratorTextoPaginaClient(),
            )
        )
    return tuple(buscadores)


def obter_service_descobrir_vagas_com_match() -> DescobrirVagasComMatch:
    """Monta o caso de uso de descoberta de vagas externas com match."""
    return DescobrirVagasComMatch(
        buscadores=_obter_buscadores_vagas_externo(),
        analisador_vaga=_obter_analisador_de_vaga(),
        extrator_curriculo=ExtratorCurriculoClient(),
        calcular_score=_obter_calcular_ats_score(),
    )


ServiceDescobrirVagasComMatchDep = Annotated[
    DescobrirVagasComMatch, Depends(obter_service_descobrir_vagas_com_match)
]


def obter_service_candidatar_na_vaga_externa() -> CandidatarNaVagaExterna:
    """Monta o caso de uso de candidatura em um clique a uma vaga externa."""
    return CandidatarNaVagaExterna(
        extrator=ExtratorCurriculoClient(),
        analisador_vaga=_obter_analisador_de_vaga(),
        ajustador_texto=AjustadorTextoClient(),
        gerador_pdf=GeradorPdfClient(),
        calcular_ats_score=_obter_calcular_ats_score(),
        gerador_carta=GerarCartaApresentacaoClient(),
    )


ServiceCandidatarNaVagaExternaDep = Annotated[
    CandidatarNaVagaExterna, Depends(obter_service_candidatar_na_vaga_externa)
]


def obter_service_criar_candidatura(
    repositorio_candidatura: Annotated[
        CandidaturaRepository, Depends(obter_repositorio_candidatura)
    ],
    repositorio_vaga: Annotated[VagaRepository, Depends(obter_repositorio_vaga)],
) -> CriarCandidatura:
    return CriarCandidatura(
        repositorio_candidatura=repositorio_candidatura,
        repositorio_vaga=repositorio_vaga,
    )


ServiceCriarCandidaturaDep = Annotated[
    CriarCandidatura, Depends(obter_service_criar_candidatura)
]


def obter_service_confirmar_candidatura_ajustada(
    repositorio_candidatura: RepositorioCandidaturaDep,
    repositorio_vaga: RepositorioVagaDep,
    repositorio_curriculo_salvo: RepositorioCurriculoSalvoDep,
    repositorio_curriculo_adaptado: RepositorioCurriculoAdaptadoDep,
) -> ConfirmarCandidaturaAjustada:
    return ConfirmarCandidaturaAjustada(
        repositorio_candidatura=repositorio_candidatura,
        repositorio_vaga=repositorio_vaga,
        repositorio_curriculo_salvo=repositorio_curriculo_salvo,
        repositorio_curriculo_adaptado=repositorio_curriculo_adaptado,
    )


ServiceConfirmarCandidaturaAjustadaDep = Annotated[
    ConfirmarCandidaturaAjustada, Depends(obter_service_confirmar_candidatura_ajustada)
]


def obter_service_listar_candidaturas_por_status(
    repositorio: Annotated[
        CandidaturaRepository, Depends(obter_repositorio_candidatura)
    ],
) -> ListarCandidaturasPorStatus:
    return ListarCandidaturasPorStatus(repositorio_candidatura=repositorio)


ServiceListarCandidaturasDep = Annotated[
    ListarCandidaturasPorStatus, Depends(obter_service_listar_candidaturas_por_status)
]


def obter_service_mover_candidatura(
    repositorio: Annotated[
        CandidaturaRepository, Depends(obter_repositorio_candidatura)
    ],
) -> MoverCandidatura:
    return MoverCandidatura(repositorio_candidatura=repositorio)


ServiceMoverCandidaturaDep = Annotated[
    MoverCandidatura, Depends(obter_service_mover_candidatura)
]


def obter_service_entrar_ou_criar_perfil(
    repositorio: Annotated[PerfilRepository, Depends(obter_repositorio_perfil)],
) -> EntrarOuCriarPerfil:
    return EntrarOuCriarPerfil(_repositorio_perfil=repositorio)


ServiceEntrarOuCriarPerfilDep = Annotated[
    EntrarOuCriarPerfil, Depends(obter_service_entrar_ou_criar_perfil)
]


def obter_service_salvar_perfil_estruturado(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
) -> SalvarPerfilEstruturado:
    return SalvarPerfilEstruturado(repositorio=repositorio)


ServiceSalvarPerfilEstruturadoDep = Annotated[
    SalvarPerfilEstruturado, Depends(obter_service_salvar_perfil_estruturado)
]


def obter_service_migrar_experiencias_do_perfil(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
    estruturador: Annotated[EstruturarExperienciaService, Depends(obter_estruturador_de_experiencia)],
) -> MigrarExperienciasDoPerfil:
    return MigrarExperienciasDoPerfil(repositorio=repositorio, estruturador=estruturador)


ServiceMigrarExperienciasDoPerfilDep = Annotated[
    MigrarExperienciasDoPerfil, Depends(obter_service_migrar_experiencias_do_perfil)
]


def obter_service_adicionar_conquista_a_experiencia(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
) -> AdicionarConquistaAExperiencia:
    return AdicionarConquistaAExperiencia(repositorio=repositorio)


ServiceAdicionarConquistaAExperienciaDep = Annotated[
    AdicionarConquistaAExperiencia, Depends(obter_service_adicionar_conquista_a_experiencia)
]


def obter_service_aplicar_elucidacao_no_perfil(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
) -> AplicarElucidacaoNoPerfil:
    return AplicarElucidacaoNoPerfil(repositorio=repositorio)


def obter_service_aplicar_completude_no_perfil(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
) -> AplicarCompletudeNoPerfil:
    return AplicarCompletudeNoPerfil(repositorio=repositorio)


ServiceAplicarCompletudeNoPerfilDep = Annotated[
    AplicarCompletudeNoPerfil, Depends(obter_service_aplicar_completude_no_perfil)
]


ServiceAplicarElucidacaoNoPerfilDep = Annotated[
    AplicarElucidacaoNoPerfil, Depends(obter_service_aplicar_elucidacao_no_perfil)
]


def obter_service_aplicar_adicao_de_skill_no_perfil(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
) -> AplicarAdicaoDeSkillNoPerfil:
    return AplicarAdicaoDeSkillNoPerfil(repositorio=repositorio)


ServiceAplicarAdicaoDeSkillNoPerfilDep = Annotated[
    AplicarAdicaoDeSkillNoPerfil, Depends(obter_service_aplicar_adicao_de_skill_no_perfil)
]


def obter_service_verificar_conquistas_parecidas() -> VerificarConquistasParecidas:
    return VerificarConquistasParecidas()


ServiceVerificarConquistasParecidasDep = Annotated[
    VerificarConquistasParecidas, Depends(obter_service_verificar_conquistas_parecidas)
]


def obter_service_buscar_perfil_estruturado(
    repositorio: Annotated[
        PerfilEstruturadoRepository, Depends(obter_repositorio_perfil_estruturado)
    ],
) -> BuscarPerfilEstruturado:
    return BuscarPerfilEstruturado(repositorio=repositorio)


ServiceBuscarPerfilEstruturadoDep = Annotated[
    BuscarPerfilEstruturado, Depends(obter_service_buscar_perfil_estruturado)
]


def obter_service_listar_curriculos_salvos(
    repositorio: Annotated[
        CurriculoSalvoRepository, Depends(obter_repositorio_curriculo_salvo)
    ],
) -> ListarCurriculosSalvos:
    return ListarCurriculosSalvos(_repositorio_curriculo_salvo=repositorio)


ServiceListarCurriculosSalvosDep = Annotated[
    ListarCurriculosSalvos, Depends(obter_service_listar_curriculos_salvos)
]


def obter_service_remover_curriculo_salvo(
    repositorio: Annotated[
        CurriculoSalvoRepository, Depends(obter_repositorio_curriculo_salvo)
    ],
) -> RemoverCurriculoSalvo:
    return RemoverCurriculoSalvo(_repositorio_curriculo_salvo=repositorio)


ServiceRemoverCurriculoSalvoDep = Annotated[
    RemoverCurriculoSalvo, Depends(obter_service_remover_curriculo_salvo)
]


def obter_estruturador_de_experiencia() -> EstruturarExperienciaService:
    return EstruturarExperienciaService(CompletadorBlocosExperienciaOpenAIClient())


def obter_service_importar_perfil_de_pdf(
    estruturador: Annotated[EstruturarExperienciaService, Depends(obter_estruturador_de_experiencia)],
) -> ImportarPerfilDePdf:
    return ImportarPerfilDePdf(extrator=ExtratorPerfilEstruturadoClient(), estruturador=estruturador)


ServiceImportarPerfilDePdfDep = Annotated[
    ImportarPerfilDePdf, Depends(obter_service_importar_perfil_de_pdf)
]


def obter_service_gerar_carta_apresentacao() -> GerarCartaApresentacao:
    return GerarCartaApresentacao(gerador_carta=GerarCartaApresentacaoClient())


ServiceGerarCartaApresentacaoDep = Annotated[
    GerarCartaApresentacao, Depends(obter_service_gerar_carta_apresentacao)
]


def obter_service_criar_token_captura(
    repositorio: RepositorioTokenDep,
) -> CriarTokenCaptura:
    return CriarTokenCaptura(_repositorio=repositorio)


ServiceCriarTokenCapturaDep = Annotated[
    CriarTokenCaptura, Depends(obter_service_criar_token_captura)
]
