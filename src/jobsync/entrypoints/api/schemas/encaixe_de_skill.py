"""Schemas Pydantic da adição rápida de skill do ATS (JOB-0050)."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from jobsync.curriculo.domain.adicao_de_skill import ExperienciaParaEncaixe, PropostaDeEncaixe
from jobsync.curriculo.service_layer.propor_encaixe_de_skill import ProporEncaixeDeSkillInputDto
from jobsync.entrypoints.api.schemas.elucidacao import ContextoDaVagaRequest


class ExperienciaParaEncaixeRequest(BaseModel):
    """Uma experiência marcada pelo candidato, com as responsabilidades atuais do formulário."""

    indice: int = Field(ge=0, description="Posição da experiência no currículo em edição.")
    cargo: str = Field(default="", description="Cargo da experiência.")
    empresa: str = Field(default="", description="Empresa da experiência.")
    responsabilidades: list[str] = Field(default_factory=list, description="Responsabilidades atuais, uma por item.")

    def to_domain(self) -> ExperienciaParaEncaixe:
        return ExperienciaParaEncaixe(self.indice, self.cargo, self.empresa, tuple(self.responsabilidades))


class EncaixeDeSkillRequest(ContextoDaVagaRequest):
    """A skill do ATS a adicionar e as experiências em que o candidato a usou."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "descricao_vaga": "Backend com Redis e Java.",
                "idioma_alvo": "pt",
                "skill": "Redis",
                "experiencias": [
                    {
                        "indice": 0,
                        "cargo": "Dev",
                        "empresa": "Acme",
                        "responsabilidades": ["Mantive APIs de pagamento."],
                    }
                ],
            }
        }
    )

    skill: str = Field(description="Tecnologia apontada pelo ATS que o candidato quer adicionar.")
    experiencias: list[ExperienciaParaEncaixeRequest] = Field(
        min_length=1, description="Experiências marcadas pelo candidato."
    )

    def to_dto(self) -> ProporEncaixeDeSkillInputDto:
        """O DTO do caso de uso; levanta ValueError se a vaga ou uma experiência for inválida."""
        return ProporEncaixeDeSkillInputDto(
            skill=self.skill,
            experiencias=tuple(experiencia.to_domain() for experiencia in self.experiencias),
            contexto=self.contexto_da_vaga(),
        )


class PropostaDeEncaixeResponse(BaseModel):
    indice_experiencia: int = Field(description="Experiência da proposta.")
    indice_responsabilidade: int = Field(description="Responsabilidade da experiência que seria reescrita.")
    original: str = Field(description="Texto atual da responsabilidade.")
    reescrita: str = Field(description="Texto proposto, com a tecnologia; nada foi alterado.")


class PropostasDeEncaixeResponse(BaseModel):
    propostas: list[PropostaDeEncaixeResponse] = Field(
        description="No máximo uma por experiência; vazio quando nenhuma responsabilidade comporta a skill."
    )

    @classmethod
    def from_dto(cls, propostas: tuple[PropostaDeEncaixe, ...]) -> PropostasDeEncaixeResponse:
        return cls(
            propostas=[
                PropostaDeEncaixeResponse(
                    indice_experiencia=p.indice_experiencia,
                    indice_responsabilidade=p.indice_responsabilidade,
                    original=p.original,
                    reescrita=p.reescrita,
                )
                for p in propostas
            ]
        )
