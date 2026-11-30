"""Domain Service: calcula o ATS Score de um currículo adaptado em relação a uma vaga.

Lógica pura de domínio (sem porta/infraestrutura): compara os requisitos explícitos da vaga com o
conteúdo do currículo pelo casamento léxico (palavra inteira, catálogo, versão, grupos). Stateless,
sem dependência de repositório ou serviço externo.
"""
from __future__ import annotations

from typing import Protocol

from jobsync.vaga import AnaliseVaga, CategoriaRequisitoTecnico, ImportanciaRequisito, TipoRequisitoTecnico

from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito
from jobsync.ats_score.domain.casamento_lexico import CasadorLexico
from jobsync.ats_score.domain.resultado_ats_score import ResultadoAtsScore

_COBERTURA = {
    SituacaoRequisito.COBERTO_COM_EVIDENCIA: 1.0,
    SituacaoRequisito.APENAS_CITADO: 1.0,
    SituacaoRequisito.ADJACENTE: 0.7,
    SituacaoRequisito.PARCIAL: 0.5,
    SituacaoRequisito.INCERTO: 0.5,
    SituacaoRequisito.AUSENTE: 0.0,
}
_FORA_DA_NOTA = (CategoriaRequisitoTecnico.IDIOMA, CategoriaRequisitoTecnico.SOFT_SKILL)


class _FonteDeConteudo(Protocol):
    """Contrato do objeto que fornece o conteúdo textual a ser avaliado."""

    @property
    def secoes(self) -> tuple[object, ...]:
        ...


class CalcularAtsScore:
    """Calcula a nota de aderência (0-100) e os requisitos explícitos não cobertos."""

    def __init__(self, casador: CasadorLexico | None = None) -> None:
        self._casador = casador or CasadorLexico()

    def executar(self, fonte_conteudo: _FonteDeConteudo, analise_vaga: AnaliseVaga) -> ResultadoAtsScore:
        requisitos_explicitos = [
            requisito
            for requisito in analise_vaga.requisitos
            if requisito.tipo == TipoRequisitoTecnico.EXPLICITO
        ]
        if not requisitos_explicitos:
            return ResultadoAtsScore(nota=100, requisitos_faltantes=())

        conteudo_completo = "\n".join(secao.conteudo for secao in fonte_conteudo.secoes)
        avaliacoes = self._casador.avaliar(requisitos_explicitos, conteudo_completo)

        return ResultadoAtsScore(
            nota=self._nota(avaliacoes),
            requisitos_faltantes=tuple(
                avaliacao.requisito
                for avaliacao in avaliacoes
                if avaliacao.situacao == SituacaoRequisito.AUSENTE
            ),
            avaliacoes=avaliacoes,
        )

    @staticmethod
    def _nota(avaliacoes: tuple[AvaliacaoRequisito, ...]) -> int:
        """Média da cobertura. Um grupo de alternativas pesa uma vez; idioma, soft skill e contexto não entram."""
        unidades: dict[str, float] = {}
        for indice, avaliacao in enumerate(avaliacoes):
            requisito = avaliacao.requisito
            if requisito.categoria in _FORA_DA_NOTA or requisito.importancia == ImportanciaRequisito.CONTEXTO:
                continue
            chave = f"grupo:{requisito.grupo}" if requisito.grupo else f"requisito:{indice}"
            unidades[chave] = max(unidades.get(chave, 0.0), _COBERTURA[avaliacao.situacao])
        if not unidades:
            return 100
        return round(100 * sum(unidades.values()) / len(unidades))
