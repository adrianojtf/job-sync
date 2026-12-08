"""Schemas das perguntas de completude do perfil: produtos, framework do cargo atual e versão (JOB-0053)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from jobsync.curriculo.domain.completude_do_perfil import PerguntaDeCompletude
from jobsync.curriculo.service_layer.gerar_perguntas_de_completude import GerarPerguntasDeCompletudeInputDto
from jobsync.entrypoints.api.schemas.vaga import AnaliseVagaSchema

TipoDePerguntaDeCompletudeSchema = Literal["PRODUTOS", "FRAMEWORK_DO_CARGO", "VERSAO_DA_TECNOLOGIA"]


class GerarPerguntasDeCompletudeRequest(BaseModel):
    """Payload para pedir as perguntas: sem IA, só o perfil e a análise da vaga."""

    perfil_identificador: str = Field(
        min_length=1, description="Perfil estruturado lido no servidor.", examples=["perfil-1"]
    )
    analise_vaga: AnaliseVagaSchema = Field(
        description="Análise da vaga devolvida na adaptação; o cliente a reenvia para evitar nova análise por IA."
    )

    def to_dto(self) -> GerarPerguntasDeCompletudeInputDto:
        return GerarPerguntasDeCompletudeInputDto(
            perfil_identificador=self.perfil_identificador, analise_vaga=self.analise_vaga.to_domain()
        )


class PerguntaDeCompletudeSchema(BaseModel):
    tipo: TipoDePerguntaDeCompletudeSchema = Field(description="O que a pergunta completa no perfil.")
    texto: str = Field(description="A pergunta, em português do Brasil.")
    experiencia_indice: int = Field(description="Posição da experiência do perfil a que a pergunta se refere.")
    tecnologia: str | None = Field(default=None, description="A tecnologia da versão; nulo nos outros tipos.")

    @classmethod
    def from_domain(cls, pergunta: PerguntaDeCompletude) -> PerguntaDeCompletudeSchema:
        return cls(
            tipo=pergunta.tipo.value,
            texto=pergunta.texto,
            experiencia_indice=pergunta.experiencia_indice,
            tecnologia=pergunta.tecnologia,
        )


class PerguntasDeCompletudeResponse(BaseModel):
    perguntas: list[PerguntaDeCompletudeSchema] = Field(description="Perguntas ainda sem resposta no perfil.")

    @classmethod
    def from_domain(cls, perguntas: tuple[PerguntaDeCompletude, ...]) -> PerguntasDeCompletudeResponse:
        return cls(perguntas=[PerguntaDeCompletudeSchema.from_domain(p) for p in perguntas])
