"""Value Object: uma pendência apontada pela auditoria do currículo (JOB-0053).

A severidade decide o que o usuário precisa fazer: uma pendência crítica exige o reconhecimento
antes do PDF; uma de atenção nunca bloqueia. A mensagem e a ação não carregam texto do currículo
além do nome da seção, da tecnologia ou do cargo, para poderem ir a log e à tela sem risco.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum


class SeveridadeDaPendencia(Enum):
    CRITICA = "CRITICA"
    ATENCAO = "ATENCAO"


class CodigoDePendencia(Enum):
    OBRIGATORIO_SEM_EVIDENCIA = "OBRIGATORIO_SEM_EVIDENCIA"
    IDIOMA_ABAIXO_DO_NIVEL = "IDIOMA_ABAIXO_DO_NIVEL"
    IDIOMA_SEM_NIVEL_CEFR = "IDIOMA_SEM_NIVEL_CEFR"
    VERSAO_NAO_CONFIRMADA = "VERSAO_NAO_CONFIRMADA"
    METRICA_REPETIDA = "METRICA_REPETIDA"
    RESPONSABILIDADES_CLONADAS = "RESPONSABILIDADES_CLONADAS"
    SKILL_SEM_EVIDENCIA = "SKILL_SEM_EVIDENCIA"
    VOZ_OU_TEMPO_MISTURADOS = "VOZ_OU_TEMPO_MISTURADOS"
    METRICA_FRACA = "METRICA_FRACA"
    PROJETO_PESSOAL_EM_DESTAQUE = "PROJETO_PESSOAL_EM_DESTAQUE"
    PERIODOS_SOBREPOSTOS = "PERIODOS_SOBREPOSTOS"


@dataclass(frozen=True)
class PendenciaDoCurriculo:
    codigo: CodigoDePendencia
    severidade: SeveridadeDaPendencia
    secao: str
    mensagem: str
    acao: str

    def __post_init__(self) -> None:
        if not self.mensagem or not self.mensagem.strip():
            raise ValueError("A pendência precisa de uma mensagem.")
        if not self.acao or not self.acao.strip():
            raise ValueError("A pendência precisa de uma ação sugerida.")


def ha_critica(pendencias: Iterable[PendenciaDoCurriculo]) -> bool:
    """Indica se alguma pendência exige o reconhecimento do usuário antes do PDF."""
    return any(pendencia.severidade == SeveridadeDaPendencia.CRITICA for pendencia in pendencias)


class PendenciasCriticasNaoReconhecidas(RuntimeError):
    """O rascunho tem pendências críticas e o usuário ainda não escolheu gerar mesmo assim."""

    def __init__(self, quantidade: int) -> None:
        self.quantidade = quantidade
        super().__init__(
            f"O currículo tem {quantidade} pendência(s) crítica(s). "
            "Resolva ou reconheça para gerar o PDF."
        )


def exigir_reconhecimento_das_criticas(
    pendencias: Iterable[PendenciaDoCurriculo], reconhecidas: bool
) -> None:
    """O checkpoint do PDF: crítica sem o "gerar mesmo assim" do usuário não passa; atenção passa."""
    criticas = sum(1 for p in pendencias if p.severidade == SeveridadeDaPendencia.CRITICA)
    if criticas and not reconhecidas:
        raise PendenciasCriticasNaoReconhecidas(criticas)


def resumo_para_log(pendencias: Iterable[PendenciaDoCurriculo]) -> str:
    """Contagens por código e por severidade, sem nenhum texto do currículo: o que pode ir a log."""
    pendencias = tuple(pendencias)
    por_codigo = Counter(pendencia.codigo.value for pendencia in pendencias)
    partes = [f"{codigo}={quantidade}" for codigo, quantidade in sorted(por_codigo.items())]
    criticas = sum(1 for p in pendencias if p.severidade == SeveridadeDaPendencia.CRITICA)
    partes.extend([f"criticas={criticas}", f"atencao={len(pendencias) - criticas}"])
    return " ".join(partes)
