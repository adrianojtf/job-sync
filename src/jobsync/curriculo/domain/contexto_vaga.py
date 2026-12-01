"""Value Object: contexto da vaga-alvo usado para ajustar um trecho do currículo.

Agrupa o que as portas de ajuste precisam saber da vaga, para que os casos de
uso de sugestão recebam um único parâmetro, presente ou ausente.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from jobsync.curriculo.domain.competencias import CategoriaCompetencia
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.vaga.domain.analise_vaga import AnaliseVaga

IDIOMAS_ALVO_SUPORTADOS = ("pt", "en")


@dataclass(frozen=True)
class ContextoVaga:
    """Descrição, idioma alvo, análise estruturada e cargo-alvo (título) da vaga.

    `conquistas_do_historico` são as conquistas aprovadas do candidato (JOB-0042 e JOB-0043): fatos
    que o histórico sustenta e que o resumo pode usar como base.

    `experiencias_atuais` e `competencias_atuais` são o currículo como o usuário o deixou na revisão,
    com as edições ainda não salvas: o resumo é refeito a partir deles.
    """

    descricao_vaga: str
    idioma_alvo: str
    analise_vaga: AnaliseVaga
    cargo_alvo: str = ""
    conquistas_do_historico: tuple[str, ...] = ()
    termos_pessoais: tuple[str, ...] = ()
    """Nome, e-mail e links do candidato: removidos do texto antes de ele ir a um provedor de IA."""
    experiencias_atuais: tuple[ExperienciaAdaptada, ...] = ()
    competencias_atuais: tuple[CategoriaCompetencia, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "cargo_alvo", (self.cargo_alvo or "").strip())
        if not self.descricao_vaga or not self.descricao_vaga.strip():
            raise ValueError("A descrição da vaga é obrigatória.")
        if self.idioma_alvo not in IDIOMAS_ALVO_SUPORTADOS:
            raise ValueError(
                f"idioma alvo inválido: '{self.idioma_alvo}'. "
                f"Idiomas suportados: {sorted(IDIOMAS_ALVO_SUPORTADOS)}"
            )

    def com_curriculo_atual(
        self,
        experiencias: tuple[ExperienciaAdaptada, ...],
        competencias: tuple[CategoriaCompetencia, ...],
    ) -> ContextoVaga:
        """Contexto com as experiências e competências que o usuário tem agora na revisão."""
        return replace(self, experiencias_atuais=experiencias, competencias_atuais=competencias)

    @property
    def tem_curriculo_atual(self) -> bool:
        return bool(self.experiencias_atuais or self.competencias_atuais)
