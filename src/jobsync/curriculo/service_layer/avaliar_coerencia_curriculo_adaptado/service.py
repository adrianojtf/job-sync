"""Caso de uso: avaliar a coerência do currículo adaptado em revisão (JOB-0052).

Compara cada seção do rascunho com o perfil de origem e a vaga: uma chamada por seção, em paralelo
no executor, mais uma para o rascunho inteiro. O resultado é um aviso e nunca bloqueia o fluxo.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from jobsync.curriculo.domain.avaliacao_coerencia import (
    AvaliacaoCoerencia,
    AvaliacaoSecao,
    SecaoParaAvaliacao,
    TipoSecaoAvaliada,
    casar_experiencia,
)
from jobsync.curriculo.domain.avaliador_coerencia_port import AvaliadorCoerenciaPort
from jobsync.curriculo.domain.competencias import categorias_para_texto
from jobsync.curriculo.domain.curriculo import TipoSecao
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado.dtos import (
    AvaliarCoerenciaInputDto,
)
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado.exceptions import (
    AvaliacaoCoerenciaIndisponivel,
    PerfilDeOrigemNaoEncontrado,
)
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado.validator import (
    AvaliarCoerenciaInputValidator,
)
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorDeTarefas
from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _SecaoComBase:
    secao: SecaoParaAvaliacao
    base: str


class AvaliarCoerenciaCurriculoAdaptado:
    def __init__(
        self,
        avaliador: AvaliadorCoerenciaPort,
        perfis: PerfilDeOrigemPort,
        executor: ExecutorDeTarefas,
    ) -> None:
        self._avaliador = avaliador
        self._perfis = perfis
        self._executor = executor

    def executar(self, input_dto: AvaliarCoerenciaInputDto) -> AvaliacaoCoerencia:
        AvaliarCoerenciaInputValidator.validar(input_dto)
        perfil = self._perfis.buscar(input_dto.perfil_identificador)
        if perfil is None:
            raise PerfilDeOrigemNaoEncontrado()
        if not perfil.texto_base.strip():
            raise ValueError("O perfil não tem conteúdo para servir de base à avaliação.")

        secoes = self._montar_secoes(input_dto, perfil)
        termos = self._termos_pessoais(perfil, input_dto.rascunho)
        tarefas = [
            (lambda item=item: self._avaliar_secao(item, input_dto.descricao_vaga, termos))
            for item in secoes
        ]
        try:
            with medir_etapa("avaliar_coerencia_curriculo", secoes=len(tarefas)):
                avaliadas = self._executor.executar_todas(tarefas)
        except (RuntimeError, ValueError) as erro:
            _logger.warning(
                "avaliacao_coerencia secoes=%d status=indisponivel erro=%s", len(tarefas), type(erro).__name__
            )
            raise AvaliacaoCoerenciaIndisponivel() from erro

        avaliacao = AvaliacaoCoerencia(secoes=avaliadas)
        _logger.info(
            "avaliacao_coerencia secoes=%d score_geral=%d sinalizadas=%d status=ok",
            len(avaliacao.secoes),
            avaliacao.score_geral,
            len(avaliacao.secoes_sinalizadas),
        )
        return avaliacao

    def _avaliar_secao(
        self, item: _SecaoComBase, descricao_vaga: str, termos_pessoais: tuple[str, ...]
    ) -> AvaliacaoSecao:
        with medir_etapa("avaliar_secao_coerencia", tipo=item.secao.tipo.value):
            return self._avaliador.avaliar(item.secao, item.base, descricao_vaga, termos_pessoais)

    @staticmethod
    def _montar_secoes(input_dto: AvaliarCoerenciaInputDto, perfil: PerfilDeOrigem) -> list[_SecaoComBase]:
        rascunho = input_dto.rascunho
        secoes: list[_SecaoComBase] = []

        resumo = _texto_da_secao(rascunho, TipoSecao.PERFIL)
        if resumo:
            secoes.append(
                _SecaoComBase(
                    SecaoParaAvaliacao(TipoSecaoAvaliada.RESUMO, "Resumo", resumo), perfil.texto_base
                )
            )

        for experiencia in rascunho.experiencias or ():
            casada = casar_experiencia(
                experiencia.empresa, experiencia.periodo, experiencia.cargo, perfil.experiencias
            )
            secoes.append(
                _SecaoComBase(
                    SecaoParaAvaliacao(
                        TipoSecaoAvaliada.EXPERIENCIA,
                        f"Experiência: {experiencia.cargo} na {experiencia.empresa}",
                        experiencia.para_texto(input_dto.idioma_alvo),
                    ),
                    casada.texto_completo if casada else "",
                )
            )

        competencias = (
            categorias_para_texto(rascunho.competencias)
            if rascunho.competencias
            else _texto_da_secao(rascunho, TipoSecao.TECNOLOGIAS)
        )
        if competencias:
            secoes.append(
                _SecaoComBase(
                    SecaoParaAvaliacao(TipoSecaoAvaliada.COMPETENCIAS, "Competências", competencias),
                    perfil.texto_base,
                )
            )

        secoes.append(
            _SecaoComBase(
                SecaoParaAvaliacao(
                    TipoSecaoAvaliada.RASCUNHO_INTEIRO,
                    "Rascunho inteiro",
                    _texto_do_rascunho_inteiro(rascunho, input_dto.idioma_alvo),
                ),
                "",
            )
        )
        return secoes

    @staticmethod
    def _termos_pessoais(perfil: PerfilDeOrigem, rascunho: RascunhoCurriculoAdaptado) -> tuple[str, ...]:
        candidatos = (*perfil.termos_pessoais, rascunho.nome_completo, rascunho.email, rascunho.linkedin)
        return tuple(dict.fromkeys(termo.strip() for termo in candidatos if termo and termo.strip()))


def _texto_da_secao(rascunho: RascunhoCurriculoAdaptado, tipo: TipoSecao) -> str:
    return next((secao.conteudo for secao in rascunho.secoes if secao.tipo is tipo), "")


def _texto_do_rascunho_inteiro(rascunho: RascunhoCurriculoAdaptado, idioma_alvo: str) -> str:
    """As seções do currículo com título, sem nome, e-mail nem links."""
    curriculo = rascunho.para_curriculo(idioma_alvo)
    return "\n\n".join(f"{secao.titulo}\n{secao.conteudo}" for secao in curriculo.secoes)
