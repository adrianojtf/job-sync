"""Domain Service: calcula o ATS Score de um currículo adaptado em relação a uma vaga.

Lógica pura de domínio (sem porta/infraestrutura): compara os requisitos da vaga com o conteúdo do
currículo (casamento léxico, anos de experiência pelas datas) e calcula a nota por barreira e
ranking. Stateless, sem dependência de repositório ou serviço externo.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import date
from typing import Protocol

from jobsync.vaga import AnaliseVaga, CategoriaRequisitoTecnico, ProfundidadeExigida, TipoRequisitoTecnico

from jobsync.ats_score.domain.anos_de_experiencia import CalculadorDeAnosDeExperiencia
from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.ats_score.domain.avaliador_de_evidencia_port import (
    AvaliadorDeEvidenciaPort,
    PedidoDeEvidencia,
    RespostaDeEvidencia,
)
from jobsync.ats_score.domain.calculador_de_nota import AlertaAts, CalculadorDeNota
from jobsync.ats_score.domain.casamento_lexico import CasadorLexico
from jobsync.ats_score.domain.resultado_ats_score import ResultadoAtsScore
from jobsync.ats_score.domain.selecionador_de_trechos import SelecionadorDeTrechos
from jobsync.shared_kernel.domain.anonimizador_de_texto import AnonimizadorDeTexto

_COBERTAS = (SituacaoRequisito.COBERTO_COM_EVIDENCIA, SituacaoRequisito.APENAS_CITADO, SituacaoRequisito.ADJACENTE)
_LIMIAR_COMPROVADO = 0.75
_LIMIAR_AUSENTE = 0.25
_NIVEL_DE_USO_EXIGIDO = {ProfundidadeExigida.SOLIDO: 2, ProfundidadeExigida.AVANCADO: 3}


class _FonteDeConteudo(Protocol):
    """Contrato do objeto que fornece o conteúdo textual a ser avaliado."""

    @property
    def secoes(self) -> tuple[object, ...]:
        ...


class CalcularAtsScore:
    """Calcula a nota de aderência (0-100) e os requisitos explícitos ausentes."""

    def __init__(
        self,
        casador: CasadorLexico | None = None,
        calculador_de_nota: CalculadorDeNota | None = None,
        calculador_de_anos: CalculadorDeAnosDeExperiencia | None = None,
        hoje: Callable[[], date] = date.today,
        avaliador_de_evidencia: AvaliadorDeEvidenciaPort | None = None,
        selecionador_de_trechos: SelecionadorDeTrechos | None = None,
    ) -> None:
        self._casador = casador or CasadorLexico()
        self._calculador_de_nota = calculador_de_nota or CalculadorDeNota()
        self._calculador_de_anos = calculador_de_anos or CalculadorDeAnosDeExperiencia()
        self._hoje = hoje
        self._avaliador_de_evidencia = avaliador_de_evidencia
        self._selecionador_de_trechos = selecionador_de_trechos or SelecionadorDeTrechos()

    def executar(self, fonte_conteudo: _FonteDeConteudo, analise_vaga: AnaliseVaga) -> ResultadoAtsScore:
        avaliaveis = [
            requisito
            for requisito in analise_vaga.requisitos
            if requisito.tipo == TipoRequisitoTecnico.EXPLICITO
            or requisito.categoria == CategoriaRequisitoTecnico.IDIOMA
        ]
        if not avaliaveis:
            return ResultadoAtsScore(nota=None, requisitos_faltantes=(), inconclusiva=True)

        conteudo_completo = "\n".join(secao.conteudo for secao in fonte_conteudo.secoes)
        avaliacoes = self._casador.avaliar(avaliaveis, conteudo_completo)
        avaliacoes, alertas_de_evidencia = self._aplicar_evidencia(avaliacoes, fonte_conteudo, conteudo_completo)
        avaliacoes, anos_calculados, alertas_de_anos = self._aplicar_anos(avaliacoes, conteudo_completo)
        nota = self._calculador_de_nota.calcular(avaliacoes)

        return ResultadoAtsScore(
            nota=nota.nota,
            requisitos_faltantes=tuple(
                avaliacao.requisito
                for avaliacao in avaliacoes
                if avaliacao.situacao == SituacaoRequisito.AUSENTE
            ),
            avaliacoes=avaliacoes,
            faixa=nota.faixa,
            inconclusiva=nota.inconclusiva,
            alertas=(*nota.alertas, *alertas_de_evidencia, *alertas_de_anos),
            anos_calculados=anos_calculados,
        )

    def _aplicar_evidencia(
        self, avaliacoes: tuple[AvaliacaoRequisito, ...], fonte_conteudo: object, conteudo: str
    ) -> tuple[tuple[AvaliacaoRequisito, ...], tuple[AlertaAts, ...]]:
        """Consulta o avaliador só para requisito descritivo incerto e para profundidade sólida ou avançada.

        Sem avaliador ou em caso de falha, a situação léxica fica e o resultado traz um aviso. Sem trecho
        do currículo, nunca há cobertura por evidência.
        """
        candidatos = [indice for indice, avaliacao in enumerate(avaliacoes) if self._precisa_de_evidencia(avaliacao)]
        if not candidatos:
            return avaliacoes, ()
        if self._avaliador_de_evidencia is None:
            return avaliacoes, (AlertaAts("EVIDENCIA_INDISPONIVEL"),)

        anonimizador = AnonimizadorDeTexto.para_nome(
            getattr(fonte_conteudo, "nome_completo", ""),
            getattr(fonte_conteudo, "email", ""),
            getattr(fonte_conteudo, "linkedin", ""),
        )
        trechos_por_indice: dict[int, tuple[str, ...]] = {}
        pedidos: list[PedidoDeEvidencia] = []
        for indice in candidatos:
            trechos = self._selecionador_de_trechos.selecionar(avaliacoes[indice].requisito, conteudo)
            if trechos:
                trechos_por_indice[indice] = trechos
                pedidos.append(
                    PedidoDeEvidencia(
                        indice,
                        avaliacoes[indice].requisito,
                        tuple(anonimizador.anonimizar(trecho) for trecho in trechos),
                    )
                )
        if not pedidos:
            return avaliacoes, ()
        try:
            respostas = {r.indice: r for r in self._avaliador_de_evidencia.avaliar(pedidos)}
        except (RuntimeError, ValueError):
            return avaliacoes, (AlertaAts("EVIDENCIA_INDISPONIVEL"),)

        atualizadas = list(avaliacoes)
        for indice, resposta in respostas.items():
            atualizadas[indice] = self._com_evidencia(avaliacoes[indice], resposta, trechos_por_indice[indice][0])
        return tuple(atualizadas), ()

    @staticmethod
    def _precisa_de_evidencia(avaliacao: AvaliacaoRequisito) -> bool:
        requisito = avaliacao.requisito
        if avaliacao.via_grupo:
            return False
        if requisito.descritivo and avaliacao.situacao == SituacaoRequisito.INCERTO:
            return True
        return (
            requisito.profundidade in _NIVEL_DE_USO_EXIGIDO
            and avaliacao.situacao in (SituacaoRequisito.APENAS_CITADO, SituacaoRequisito.ADJACENTE)
        )

    @staticmethod
    def _com_evidencia(
        avaliacao: AvaliacaoRequisito, resposta: RespostaDeEvidencia, trecho: str
    ) -> AvaliacaoRequisito:
        coberto = AvaliacaoRequisito(avaliacao.requisito, SituacaoRequisito.COBERTO_COM_EVIDENCIA, trecho)
        if avaliacao.situacao == SituacaoRequisito.INCERTO:
            if resposta.comprova >= _LIMIAR_COMPROVADO:
                return coberto
            if resposta.comprova < _LIMIAR_AUSENTE:
                return replace(avaliacao, situacao=SituacaoRequisito.AUSENTE, trecho_de_apoio=None)
            return avaliacao
        exigido = _NIVEL_DE_USO_EXIGIDO[avaliacao.requisito.profundidade]
        if resposta.comprova >= _LIMIAR_COMPROVADO and resposta.nivel_de_uso >= exigido:
            return coberto
        return replace(avaliacao, situacao=SituacaoRequisito.PARCIAL)

    def _aplicar_anos(
        self, avaliacoes: tuple[AvaliacaoRequisito, ...], conteudo: str
    ) -> tuple[tuple[AvaliacaoRequisito, ...], float | None, tuple[AlertaAts, ...]]:
        """Anos abaixo do exigido dão cobertura parcial; sem períodos no texto, só um alerta."""
        if not any(avaliacao.requisito.anos_minimos for avaliacao in avaliacoes):
            return avaliacoes, None, ()
        anos = self._calculador_de_anos.calcular(conteudo, self._hoje())
        if not anos.calculavel:
            return avaliacoes, None, (AlertaAts("ANOS_NAO_CALCULAVEIS"),)
        ajustadas = tuple(
            replace(avaliacao, situacao=SituacaoRequisito.PARCIAL)
            if self._faltam_anos(avaliacao, anos.meses)
            else avaliacao
            for avaliacao in avaliacoes
        )
        return ajustadas, anos.anos, ()

    @staticmethod
    def _faltam_anos(avaliacao: AvaliacaoRequisito, meses: int) -> bool:
        exigidos = avaliacao.requisito.anos_minimos
        return bool(exigidos) and avaliacao.situacao in _COBERTAS and meses < exigidos * 12
