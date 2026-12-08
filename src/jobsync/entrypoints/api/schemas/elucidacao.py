"""Schemas Pydantic da elucidação guiada por ATS (JOB-0049)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo, TipoDeEvidencia
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import ItemElucidado, PerguntaDeElucidacao, RespostaDoCandidato
from jobsync.curriculo.domain.refino import FocoRefino
from jobsync.entrypoints.api.schemas.curriculo import ExperienciaAdaptadaSchema, PedidoRefinoSchema
from jobsync.vaga import AnaliseVaga

DestinoLiteral = Literal["CONQUISTA", "RESPONSABILIDADE", "CONTEXTO", "SKILL"]


class AchadoAtsRequest(BaseModel):
    """O achado do ATS que o candidato quer resolver, como a análise o devolveu."""

    requisito: str = Field(description="Requisito da vaga a que o achado se refere.")
    lacuna_real: bool = Field(default=False, description="Verdadeiro sem evidência no currículo.")
    destino: DestinoLiteral = Field(description="Onde o conteúdo novo cabe (o candidato pode ter trocado).")
    tipo_evidencia: Literal["RESULTADO", "USO"] = Field(description="Resultado que mudou algo ou uso que aplicou algo.")
    indice_experiencia: int | None = Field(default=None, ge=0, description="Posição da experiência alvo.")

    def to_domain(self) -> AchadoAts:
        return AchadoAts(
            requisito=self.requisito,
            lacuna_real=self.lacuna_real,
            destino=DestinoDoConteudo[self.destino],
            tipo_evidencia=TipoDeEvidencia[self.tipo_evidencia],
            indice_experiencia=self.indice_experiencia,
        )


class ContextoDaVagaRequest(BaseModel):
    """A vaga e os termos pessoais do candidato, que os pedidos de IA da edição guiada compartilham."""

    descricao_vaga: str = Field(description="Texto completo da descrição da vaga.")
    cargo_alvo: str = Field(default="", description="Título da vaga (cargo-alvo).")
    idioma_alvo: str = Field(default="pt", description="Idioma de destino do currículo.")
    nome_completo: str = Field(default="", description="Nome do candidato, removido do texto antes de ir à IA.")
    email: str = Field(default="", description="E-mail do candidato, removido do texto antes de ir à IA.")
    linkedin: str = Field(default="", description="LinkedIn do candidato, removido do texto antes de ir à IA.")

    def contexto_da_vaga(self) -> ContextoVaga:
        """O contexto da vaga com os termos pessoais a anonimizar; levanta ValueError se for inválido."""
        return ContextoVaga(
            descricao_vaga=self.descricao_vaga,
            idioma_alvo=self.idioma_alvo,
            analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original=self.descricao_vaga),
            cargo_alvo=self.cargo_alvo,
            termos_pessoais=(self.nome_completo, self.email, self.linkedin),
        )


class ElucidacaoRequest(ContextoDaVagaRequest):
    """Achado, experiência em edição e vaga: o que o gerador de perguntas precisa."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "descricao_vaga": "Backend com Kafka e Java.",
                "cargo_alvo": "Engenheiro Backend",
                "idioma_alvo": "pt",
                "nome_completo": "Ana Souza",
                "email": "ana@ex.com",
                "achado": {
                    "requisito": "Kafka",
                    "lacuna_real": False,
                    "destino": "RESPONSABILIDADE",
                    "tipo_evidencia": "USO",
                    "indice_experiencia": 0,
                },
                "experiencia": {"cargo": "Dev", "empresa": "Acme", "periodo": "2022 - Atual", "skills": ["Java"]},
            }
        }
    )

    achado: AchadoAtsRequest = Field(description="Achado do ATS a resolver.")
    experiencia: ExperienciaAdaptadaSchema | None = Field(
        default=None,
        description="Experiência em edição; nula para itens do resumo ou das tecnologias.",
    )


class RespostaDoCandidatoRequest(BaseModel):
    pergunta: str = Field(description="Pergunta que foi feita ao candidato.")
    resposta: str = Field(description="O que o candidato respondeu; vazio para a pergunta opcional ignorada.")

    def to_domain(self) -> RespostaDoCandidato:
        return RespostaDoCandidato(self.pergunta, self.resposta)


class RedigirElucidacaoRequest(ElucidacaoRequest):
    """A elucidação mais o que o candidato respondeu às perguntas."""

    respostas: list[RespostaDoCandidatoRequest] = Field(description="Respostas às perguntas geradas.")


class PerguntaDeElucidacaoResponse(BaseModel):
    texto: str = Field(description="Pergunta ao candidato.")
    obrigatoria: bool = Field(description="Falso para a pergunta que pode ficar sem resposta.")


class PerguntasDeElucidacaoResponse(BaseModel):
    perguntas: list[PerguntaDeElucidacaoResponse] = Field(description="Perguntas, na ordem em que devem ser feitas.")

    @classmethod
    def from_dto(cls, perguntas: tuple[PerguntaDeElucidacao, ...]) -> PerguntasDeElucidacaoResponse:
        return cls(
            perguntas=[PerguntaDeElucidacaoResponse(texto=p.texto, obrigatoria=p.obrigatoria) for p in perguntas]
        )


class ItemElucidadoResponse(BaseModel):
    destino: DestinoLiteral = Field(description="Onde o texto entra na experiência.")
    texto: str = Field(description="Texto redigido a partir das respostas; nada foi salvo.")
    substitui: str | None = Field(
        default=None,
        description="Texto da responsabilidade ou conquista existente que este item edita; nulo para um item novo.",
    )


class ItensElucidadosResponse(BaseModel):
    itens: list[ItemElucidadoResponse] = Field(description="Itens para o candidato revisar; vazio se nada se sustentou.")

    @classmethod
    def from_dto(cls, itens: tuple[ItemElucidado, ...]) -> ItensElucidadosResponse:
        return cls(itens=[ItemElucidadoResponse(destino=i.destino.name, texto=i.texto, substitui=i.substitui) for i in itens])


class SugerirTextoDeItemRequest(ContextoDaVagaRequest):
    """O texto que o candidato escreveu para uma responsabilidade ou conquista, para a IA melhorar."""

    model_config = ConfigDict(extra="forbid")

    destino: Literal["RESPONSABILIDADE", "CONQUISTA"] = Field(description="Tipo do item que está sendo escrito.")
    texto: str = Field(description="Texto atual do candidato; no primeiro pedido, o requisito do ATS como rascunho.")
    requisito: str = Field(description="Requisito do ATS a que o item se refere.")
    experiencia: ExperienciaAdaptadaSchema | None = Field(
        default=None, description="Experiência em edição, para a IA conhecer o contexto e as skills."
    )
    refino: PedidoRefinoSchema = Field(
        default_factory=PedidoRefinoSchema,
        description="Tentativa e sugestões anteriores; sem ele, vale a primeira tentativa.",
    )


class SugerirTextoDeItemResponse(BaseModel):
    texto_sugerido: str = Field(description="Texto melhorado; nada foi salvo.")
    foco: FocoRefino = Field(description="Foco usado nesta sugestão, em rodízio pela tentativa.")
