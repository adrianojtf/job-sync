"""Caso de uso: adaptar um currículo (PDF ou perfil) para uma vaga, em um idioma alvo.

Orquestra as portas de extração e de ajuste de texto por seção sem conhecer os
detalhes de infraestrutura de cada uma (Dependency Inversion). Cada seção do
currículo é ajustada de forma independente: SKILLS (Competências),
Perfil, Experiências e Formação são lidos e reescritos separadamente.

O resultado é um `RascunhoCurriculoAdaptado`, não um PDF (JOB-0033): o usuário
revisa o rascunho e só então `GerarPdfCurriculoRevisado` gera o arquivo.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import date

from jobsync.curriculo import (
    ContextoVaga,
    Curriculo,
    ExperienciaAdaptada,
    IdentificadorEquivalenciasPort,
    PlanoAdaptacao,
    RascunhoCurriculoAdaptado,
    TipoSecao,
)
from jobsync.curriculo.domain.ajustador_experiencia_port import AjustadorExperienciaPort
from jobsync.curriculo.domain.alocador_de_conquistas import AlocadorDeConquistas, afinidade_com_a_vaga
from jobsync.curriculo.domain.auditoria_do_curriculo import AuditoriaDoCurriculo
from jobsync.curriculo.domain.equivalencia_tecnologia import DiretrizesExperiencia
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto
from jobsync.curriculo.domain.pendencia_do_curriculo import resumo_para_log
from jobsync.curriculo.domain.orcamento_de_curriculo import OrcamentoDeCurriculo
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.titulo_do_curriculo import TituloDoCurriculo
from jobsync.curriculo.domain.ajustador_texto_port import AjustadorTextoPort
from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.curriculo.domain.avaliador_experiencia_port import AvaliadorExperienciaPort
from jobsync.curriculo.domain.extrator_curriculo_port import ExtratorCurriculoPort
from jobsync.curriculo.domain.competencias import (
    CategoriaCompetencia,
    categorias_de_texto,
)
from jobsync.curriculo.domain.selecao_de_competencias import (
    ResultadoDaSelecao,
    SelecaoDeCompetencias,
    limitar_ao_teto,
    restringir_aos_permitidos,
)
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import (
    TITULO_COMPETENCIAS_PADRAO,
    TITULO_EXPERIENCIAS_PADRAO,
)
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga.dtos import (
    AdaptarCurriculoParaVagaInputDto,
    AdaptarCurriculoParaVagaOutputDto,
    AvaliacaoExperienciaAdaptadaDto,
    StatusAvaliacaoAutomatica,
)
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga.validator import (
    AdaptarCurriculoParaVagaInputValidator,
)
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorDeTarefas, ExecutorSequencial
from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa
from jobsync.vaga import AnaliseVaga, AvaliacaoDescricaoVaga
from jobsync.vaga.domain.avaliador_descricao_vaga_port import AvaliadorDescricaoVagaPort
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort

logger = logging.getLogger(__name__)


class AdaptarCurriculoParaVaga:
    """Caso de uso principal do sistema: lê o currículo, ajusta cada seção via IA e devolve o rascunho."""

    def __init__(
        self,
        extrator: ExtratorCurriculoPort,
        analisador_vaga: JobDescriptionAnalyzerPort,
        ajustador_texto: AjustadorTextoPort,
        avaliador_descricao_vaga: AvaliadorDescricaoVagaPort | None = None,
        ajustador_experiencia: AjustadorExperienciaPort | None = None,
        avaliador_experiencia: AvaliadorExperienciaPort | None = None,
        identificador_equivalencias: IdentificadorEquivalenciasPort | None = None,
        executor: ExecutorDeTarefas | None = None,
        auditoria: AuditoriaDoCurriculo | None = None,
    ) -> None:
        self._extrator = extrator
        self._analisador_vaga = analisador_vaga
        self._ajustador_texto = ajustador_texto
        self._avaliador_descricao_vaga = avaliador_descricao_vaga
        self._ajustador_experiencia = ajustador_experiencia
        self._avaliador_experiencia = avaliador_experiencia
        self._identificador_equivalencias = identificador_equivalencias
        self._executor = executor or ExecutorSequencial()
        self._auditoria = auditoria or AuditoriaDoCurriculo()

    def executar(self, input_dto: AdaptarCurriculoParaVagaInputDto) -> AdaptarCurriculoParaVagaOutputDto:
        AdaptarCurriculoParaVagaInputValidator.validar(input_dto)
        with medir_etapa("adaptar_curriculo"):
            return self._adaptar(input_dto)

    def _adaptar(self, input_dto: AdaptarCurriculoParaVagaInputDto) -> AdaptarCurriculoParaVagaOutputDto:
        (avaliacao_vaga, status_avaliacao_vaga), curriculo_original, analise_vaga = self._executor.executar_todas(
            [
                lambda: self._avaliar_descricao_vaga(input_dto),
                lambda: self._obter_curriculo(input_dto),
                lambda: self._analisar_vaga(input_dto),
            ]
        )
        contexto = ContextoVaga(
            descricao_vaga=input_dto.descricao_vaga,
            idioma_alvo=input_dto.idioma_alvo,
            analise_vaga=analise_vaga,
            cargo_alvo=input_dto.cargo_alvo,
            termos_pessoais=(
                curriculo_original.nome_completo,
                curriculo_original.email,
                curriculo_original.linkedin,
            ),
            conquistas_do_historico=tuple(
                conquista
                for experiencia in input_dto.experiencias_profissionais or ()
                for conquista in experiencia.conquistas
            ),
        )
        rascunho = self._montar_rascunho(curriculo_original, input_dto, contexto).com_skills_nas_competencias()
        perfil = input_dto.perfil_de_origem or self._perfil_do_curriculo(curriculo_original, input_dto)
        rascunho = self._enquadrar(rascunho, perfil, analise_vaga, input_dto)
        rascunho = self._auditar(rascunho, perfil, input_dto, analise_vaga)
        avaliacoes_experiencias = self._avaliar_experiencias(
            tuple(experiencia.para_avaliacao() for experiencia in rascunho.experiencias or ()),
            input_dto.descricao_vaga,
        )
        logger.info(
            "Rascunho adaptado gerado (secoes=%d, experiencias=%d, idioma=%s).",
            len(rascunho.secoes),
            len(rascunho.experiencias or ()),
            input_dto.idioma_alvo,
        )

        return AdaptarCurriculoParaVagaOutputDto(
            rascunho=rascunho,
            curriculo_adaptado=rascunho.para_curriculo(input_dto.idioma_alvo),
            analise_vaga=contexto.analise_vaga,
            avaliacao_vaga=avaliacao_vaga,
            status_avaliacao_vaga=status_avaliacao_vaga,
            avaliacoes_experiencias=avaliacoes_experiencias,
        )

    def _enquadrar(
        self,
        rascunho: RascunhoCurriculoAdaptado,
        perfil: PerfilDeOrigem,
        analise_vaga: AnaliseVaga,
        input_dto: AdaptarCurriculoParaVagaInputDto,
    ) -> RascunhoCurriculoAdaptado:
        """Título sob o nome e orçamento de tamanho (JOB-0053): regras de domínio, sem IA."""
        titulo = TituloDoCurriculo.derivar(
            input_dto.cargo_alvo,
            [experiencia.cargo for experiencia in perfil.experiencias],
            perfil.titulo_profissional,
        )
        rascunho = rascunho.com_titulo(titulo)
        experiencias = rascunho.experiencias
        if not experiencias:
            return rascunho
        comprimir = [
            self._auditoria.projeto_pessoal_sem_relacao(experiencia, perfil, analise_vaga)
            for experiencia in experiencias
        ]
        return rascunho.com_experiencias(OrcamentoDeCurriculo().aplicar(experiencias, comprimir))

    def _auditar(
        self,
        rascunho: RascunhoCurriculoAdaptado,
        perfil: PerfilDeOrigem,
        input_dto: AdaptarCurriculoParaVagaInputDto,
        analise_vaga: AnaliseVaga,
    ) -> RascunhoCurriculoAdaptado:
        """Anexa as pendências da auditoria local, sem IA; o conteúdo do rascunho não muda."""
        hoje = input_dto.data_referencia or date.today()
        with medir_etapa("auditar_curriculo"):
            pendencias = self._auditoria.auditar(rascunho, perfil, analise_vaga, hoje)
        logger.info("Auditoria do rascunho: %s.", resumo_para_log(pendencias))
        return rascunho.com_pendencias(pendencias)

    @staticmethod
    def _perfil_do_curriculo(
        curriculo: Curriculo, input_dto: AdaptarCurriculoParaVagaInputDto
    ) -> PerfilDeOrigem:
        """Sem perfil estruturado (fonte em PDF), o texto inteiro do currículo de partida é a base."""
        return PerfilDeOrigem(
            termos_pessoais=(),
            resumo_profissional="\n".join(secao.conteudo for secao in curriculo.secoes),
            experiencias=input_dto.experiencias_profissionais or (),
            tecnologias=(),
        )

    def _analisar_vaga(self, input_dto: AdaptarCurriculoParaVagaInputDto) -> AnaliseVaga:
        with medir_etapa("analisar_vaga"):
            return self._analisador_vaga.analisar(input_dto.descricao_vaga)

    def _obter_curriculo(self, input_dto: AdaptarCurriculoParaVagaInputDto) -> Curriculo:
        if input_dto.curriculo_pre_montado is not None:
            return input_dto.curriculo_pre_montado
        with medir_etapa("extrair_curriculo"):
            return self._extrator.extrair(input_dto.pdf_curriculo)

    def _avaliar_descricao_vaga(
        self, input_dto: AdaptarCurriculoParaVagaInputDto
    ) -> tuple[AvaliacaoDescricaoVaga | None, StatusAvaliacaoAutomatica | None]:
        if self._avaliador_descricao_vaga is None:
            return None, None
        try:
            with medir_etapa("avaliar_descricao_vaga"):
                avaliacao = self._avaliador_descricao_vaga.avaliar(input_dto.descricao_vaga)
            return avaliacao, StatusAvaliacaoAutomatica.AVALIADA
        except (RuntimeError, ValueError) as erro:
            logger.warning(
                "A avaliação Jev da descrição ficou indisponível (%s).",
                type(erro).__name__,
            )
            return None, StatusAvaliacaoAutomatica.INDISPONIVEL

    def _montar_rascunho(
        self,
        curriculo: Curriculo,
        input_dto: AdaptarCurriculoParaVagaInputDto,
        contexto: ContextoVaga,
    ) -> RascunhoCurriculoAdaptado:
        ajustar_experiencias = bool(
            input_dto.experiencias_profissionais and self._ajustador_experiencia
        )
        secao_experiencias = curriculo.obter_secao(TipoSecao.EXPERIENCIAS)
        secoes_de_texto = (
            tuple(secao for secao in curriculo.secoes if secao.tipo != TipoSecao.EXPERIENCIAS)
            if ajustar_experiencias
            else curriculo.secoes
        )
        plano = (
            self._planejar(input_dto.experiencias_profissionais, contexto)
            if ajustar_experiencias
            else PlanoAdaptacao.vazio()
        )
        selecao = self._selecionar_competencias(curriculo, input_dto, contexto, plano)
        tarefas = [
            lambda secao=secao: self._ajustar_secao(secao, contexto, plano, selecao) for secao in secoes_de_texto
        ]
        if ajustar_experiencias:
            tarefas += self._tarefas_de_ajuste_das_experiencias(input_dto.experiencias_profissionais, contexto, plano)
        resultados = self._executor.executar_todas(tarefas)
        ajustadas = resultados[: len(secoes_de_texto)]
        experiencias = tuple(resultados[len(secoes_de_texto) :]) if ajustar_experiencias else None

        secoes_ajustadas: list[SecaoCurriculo] = []
        competencias: tuple[CategoriaCompetencia, ...] = ()
        titulo_competencias = TITULO_COMPETENCIAS_PADRAO
        for secao, ajustada in zip(secoes_de_texto, ajustadas):
            if secao.tipo == TipoSecao.TECNOLOGIAS:
                competencias = self._filtrar_competencias(ajustada, selecao)
                titulo_competencias = ajustada.titulo
            else:
                secoes_ajustadas.append(ajustada)

        return RascunhoCurriculoAdaptado(
            nome_completo=curriculo.nome_completo,
            email=curriculo.email,
            linkedin=curriculo.linkedin,
            secoes=tuple(secoes_ajustadas),
            competencias=competencias or None,
            titulo_competencias=titulo_competencias,
            lacunas_tecnologia=selecao.lacunas,
            experiencias=experiencias,
            titulo_experiencias=(
                secao_experiencias.titulo
                if secao_experiencias is not None
                else TITULO_EXPERIENCIAS_PADRAO
            ),
            ajustes_tecnologia=plano.ajustes,
            contato=curriculo.contato,
        )

    def _ajustar_secao(
        self,
        secao: SecaoCurriculo,
        contexto: ContextoVaga,
        plano: PlanoAdaptacao,
        selecao: ResultadoDaSelecao,
    ) -> SecaoCurriculo:
        with medir_etapa("ajustar_secao", tipo=secao.tipo.name):
            if secao.tipo == TipoSecao.TECNOLOGIAS:
                return self._ajustador_texto.ajustar_secao(
                    secao=secao,
                    contexto=contexto,
                    ajustes=plano.equivalencias_aplicadas,
                    itens_permitidos=selecao.permitidos,
                )
            return self._ajustador_texto.ajustar_secao(
                secao=secao, contexto=contexto, ajustes=plano.equivalencias_aplicadas
            )

    def _selecionar_competencias(
        self,
        curriculo: Curriculo,
        input_dto: AdaptarCurriculoParaVagaInputDto,
        contexto: ContextoVaga,
        plano: PlanoAdaptacao,
    ) -> ResultadoDaSelecao:
        """O domínio decide o que pode entrar em Competências; a IA só agrupa e ordena (JOB-0044)."""
        secao_tecnologias = curriculo.obter_secao(TipoSecao.TECNOLOGIAS)
        itens = (
            tuple(tag for categoria in categorias_de_texto(secao_tecnologias.conteudo) for tag in categoria.tags)
            if secao_tecnologias is not None
            else ()
        )
        if input_dto.experiencias_profissionais:
            textos = tuple(
                "\n".join((experiencia.cargo, experiencia.descricao, *experiencia.conquistas))
                for experiencia in input_dto.experiencias_profissionais
            )
        else:
            secao_experiencias = curriculo.obter_secao(TipoSecao.EXPERIENCIAS)
            textos = (secao_experiencias.conteudo,) if secao_experiencias is not None else ()
        selecao = SelecaoDeCompetencias().selecionar(
            itens, textos, contexto.analise_vaga.requisitos, plano.equivalencias_aplicadas
        )
        logger.info(
            "Competências selecionadas (itens=%d, permitidos=%d, lacunas=%d, nao_tecnicos=%d).",
            len(itens),
            len(selecao.permitidos),
            len(selecao.lacunas),
            len(selecao.descartados),
        )
        return selecao

    @staticmethod
    def _filtrar_competencias(
        secao: SecaoCurriculo, selecao: ResultadoDaSelecao
    ) -> tuple[CategoriaCompetencia, ...]:
        """Descarta o que a IA acrescentou fora dos permitidos e aplica o teto."""
        da_ia = categorias_de_texto(secao.conteudo)
        permitidas = restringir_aos_permitidos(da_ia, selecao.permitidos)
        limitadas = limitar_ao_teto(permitidas, selecao.relevantes)
        descartados = sum(len(c.tags) for c in da_ia) - sum(len(c.tags) for c in permitidas)
        cortados = sum(len(c.tags) for c in permitidas) - sum(len(c.tags) for c in limitadas)
        logger.info("Competências filtradas (fora dos permitidos=%d, cortados pelo teto=%d).", descartados, cortados)
        return limitadas

    def _planejar(
        self,
        experiencias: tuple[ExperienciaParaAvaliacao, ...],
        contexto: ContextoVaga,
    ) -> PlanoAdaptacao:
        """Aponta equivalências via IA e as distribui no domínio; falha da IA vira plano vazio."""
        if self._identificador_equivalencias is None:
            return PlanoAdaptacao.vazio()
        try:
            with medir_etapa("identificar_equivalencias", experiencias=len(experiencias)):
                equivalencias = self._identificador_equivalencias.identificar(experiencias, contexto)
        except (RuntimeError, ValueError) as erro:
            logger.warning(
                "A identificação de tecnologias equivalentes ficou indisponível (%s).",
                type(erro).__name__,
            )
            return PlanoAdaptacao.vazio()

        plano = PlanoAdaptacao.distribuir(experiencias, equivalencias)
        logger.info(
            "Plano de tecnologias gerado (equivalencias=%d, trocas=%d, manutencoes=%d).",
            len(equivalencias),
            len(plano.ajustes),
            len(plano.manutencoes),
        )
        return plano

    def _tarefas_de_ajuste_das_experiencias(
        self,
        experiencias: tuple[ExperienciaParaAvaliacao, ...],
        contexto: ContextoVaga,
        plano: PlanoAdaptacao,
    ) -> list[Callable[[], ExperienciaAdaptada]]:
        ajustador = self._ajustador_experiencia
        experiencias = self._alocar_conquistas(experiencias, contexto)
        self._registrar_banco_de_conquistas(experiencias)
        return [
            lambda indice=indice, original=original: self._ajustar_experiencia(
                ajustador,
                indice,
                original,
                contexto,
                replace(
                    plano.diretrizes(indice),
                    outros_cargos_da_empresa=self._outros_cargos_da_empresa(experiencias, indice),
                ),
                len(experiencias),
            )
            for indice, original in enumerate(experiencias)
        ]

    @staticmethod
    def _alocar_conquistas(
        experiencias: tuple[ExperienciaParaAvaliacao, ...], contexto: ContextoVaga
    ) -> tuple[ExperienciaParaAvaliacao, ...]:
        """Cada conquista do banco fica em um único cargo (RF7); o texto de origem não muda."""
        alocacao = AlocadorDeConquistas().alocar(experiencias, afinidade_com_a_vaga(contexto.analise_vaga))
        return tuple(
            replace(experiencia, conquistas=alocacao[indice])
            for indice, experiencia in enumerate(experiencias)
        )

    @staticmethod
    def _outros_cargos_da_empresa(
        experiencias: tuple[ExperienciaParaAvaliacao, ...], indice: int
    ) -> tuple[str, ...]:
        """Resumo dos demais cargos na mesma empresa, para a IA diferenciar o escopo (RF8)."""
        empresa = normalizar_texto(experiencias[indice].empresa)
        if not empresa:
            return ()
        return tuple(
            f"{outra.cargo}: {outra.descricao.strip()}"
            for posicao, outra in enumerate(experiencias)
            if posicao != indice and normalizar_texto(outra.empresa) == empresa
        )

    @staticmethod
    def _ajustar_experiencia(
        ajustador: AjustadorExperienciaPort,
        indice: int,
        original: ExperienciaParaAvaliacao,
        contexto: ContextoVaga,
        diretrizes: DiretrizesExperiencia,
        total: int,
    ) -> ExperienciaAdaptada:
        with medir_etapa("ajustar_experiencia", indice=indice, total=total):
            return ajustador.ajustar(experiencia=original, contexto=contexto, diretrizes=diretrizes)

    @staticmethod
    def _registrar_banco_de_conquistas(experiencias: tuple[ExperienciaParaAvaliacao, ...]) -> None:
        """Log sem o texto das conquistas (dado pessoal): só quantas experiências têm banco."""
        com_banco = [experiencia for experiencia in experiencias if experiencia.conquistas]
        if com_banco:
            logger.info(
                "Banco de conquistas enviado à adaptação (experiencias_com_banco=%d, conquistas=%d).",
                len(com_banco),
                sum(len(experiencia.conquistas) for experiencia in com_banco),
            )

    def _avaliar_experiencias(
        self,
        experiencias: tuple[ExperienciaParaAvaliacao, ...],
        descricao_vaga: str,
    ) -> tuple[AvaliacaoExperienciaAdaptadaDto, ...]:
        if self._avaliador_experiencia is None:
            return ()

        return self._executor.executar_todas(
            [
                lambda indice=indice, experiencia=experiencia: self._avaliar_experiencia(
                    indice, experiencia, len(experiencias), descricao_vaga
                )
                for indice, experiencia in enumerate(experiencias)
            ]
        )

    def _avaliar_experiencia(
        self,
        indice: int,
        experiencia: ExperienciaParaAvaliacao,
        total: int,
        descricao_vaga: str,
    ) -> AvaliacaoExperienciaAdaptadaDto:
        try:
            with medir_etapa("avaliar_experiencia", indice=indice, total=total):
                avaliacao = self._avaliador_experiencia.avaliar(
                    experiencia=experiencia,
                    descricao_vaga=descricao_vaga,
                )
            status_avaliacao = StatusAvaliacaoAutomatica.AVALIADA
        except (RuntimeError, ValueError) as erro:
            logger.warning(
                "A avaliação Jev de uma experiência ficou indisponível (%s).",
                type(erro).__name__,
            )
            avaliacao = None
            status_avaliacao = StatusAvaliacaoAutomatica.INDISPONIVEL
        return AvaliacaoExperienciaAdaptadaDto(
            experiencia=experiencia,
            status=status_avaliacao,
            avaliacao=avaliacao,
        )
