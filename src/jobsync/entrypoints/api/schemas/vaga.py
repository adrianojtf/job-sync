"""Schemas Pydantic para endpoints do domínio de vaga."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from jobsync.entrypoints.api.schemas.avaliacao import (
    ResultadoDimensaoAvaliacaoResponse,
)
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.vaga import (
    AnaliseVaga,
    AvaliacaoDescricaoVaga,
    CategoriaRequisitoTecnico,
    DadosVaga,
    ImportanciaRequisito,
    InformacaoDoAnuncio,
    OrigemRequisitoTecnico,
    ProfundidadeExigida,
    RequisitoTecnico,
    Senioridade,
    TipoRequisitoTecnico,
    Vaga,
    VersaoExigida,
)
from jobsync.vaga.service_layer.avaliar_descricao_vaga.dtos import (
    AvaliarDescricaoVagaInputDto,
)
from jobsync.vaga.domain.idioma_detectado import IdiomaDetectado
from jobsync.vaga.service_layer.capturar_vaga.dtos import CapturarVagaInputDto
from jobsync.vaga.service_layer.detectar_idioma_da_vaga.dtos import DetectarIdiomaDaVagaInputDto
from jobsync.vaga.service_layer.extrair_dados_vaga.dtos import ExtrairDadosVagaInputDto
from jobsync.vaga.service_layer.pre_analisar_vaga.dtos import PreAnalisarVagaInputDto


class VagaCapturarRequest(BaseModel):
    """Payload para capturar uma vaga a partir de uma descrição."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "perfil_identificador": "matheus",
                "texto_descricao": "Desenvolvedor Python com experiência em FastAPI.",
                "url_origem": "https://example.com/vaga",
            }
        }
    )

    perfil_identificador: str = Field(description="Identificador único do perfil que capturou a vaga.")
    texto_descricao: str = Field(description="Texto completo da descrição da vaga.")
    url_origem: str | None = Field(
        default=None,
        description="URL de origem da vaga, quando disponível.",
    )
    cargo: str | None = Field(default=None, max_length=200, description="Título da vaga, quando identificado.")
    empresa: str | None = Field(default=None, max_length=200, description="Empresa que contrata, quando identificada.")
    local: str | None = Field(default=None, max_length=200, description="Local ou modalidade, quando identificado.")

    def to_dto(self) -> CapturarVagaInputDto:
        return CapturarVagaInputDto(
            perfil_identificador=self.perfil_identificador,
            texto_descricao=self.texto_descricao,
            url_origem=self.url_origem,
            cargo=self.cargo,
            empresa=self.empresa,
            local=self.local,
        )


class VagaResponse(BaseModel):
    """Representação de uma vaga capturada."""

    id: str = Field(description="Identificador único da vaga.")
    perfil_identificador: str = Field(description="Identificador do perfil que capturou a vaga.")
    texto_descricao: str = Field(description="Texto completo da descrição da vaga.")
    data_captura: datetime = Field(description="Data e hora em que a vaga foi capturada.")
    url_origem: str | None = Field(
        default=None,
        description="URL de origem da vaga, quando disponível.",
    )
    cargo: str | None = Field(default=None, description="Título da vaga, quando foi identificado.")
    empresa: str | None = Field(default=None, description="Empresa que contrata, quando foi identificada.")
    local: str | None = Field(default=None, description="Local ou modalidade, quando foi identificado.")

    @classmethod
    def from_dto(cls, dto: Vaga) -> VagaResponse:
        return cls(
            id=dto.id,
            perfil_identificador=dto.perfil_identificador,
            texto_descricao=dto.texto_descricao,
            data_captura=dto.data_captura,
            url_origem=dto.url_origem,
            cargo=dto.cargo,
            empresa=dto.empresa,
            local=dto.local,
        )


class VagasListagemResponse(BaseModel):
    """Resposta paginada da listagem de vagas capturadas de um perfil."""

    items: list[VagaResponse] = Field(
        default_factory=list,
        description="Lista de vagas capturadas.",
    )
    total: int = Field(description="Quantidade total de vagas na listagem.")
    limite: int = Field(description="Quantidade máxima de itens retornados.")
    offset: int = Field(description="Quantidade de itens pulados a partir do início.")

    @classmethod
    def from_dto(
        cls,
        vagas: tuple[Vaga, ...],
        limite: int = 100,
        offset: int = 0,
    ) -> VagasListagemResponse:
        return cls(
            items=[VagaResponse.from_dto(vaga) for vaga in vagas],
            total=len(vagas),
            limite=limite,
            offset=offset,
        )


class AvaliarDescricaoVagaRequest(BaseModel):
    """Payload para avaliar uma descrição de vaga sem persistir seu conteúdo."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "descricao_vaga": (
                    "Pessoa desenvolvedora Python: desenvolver APIs, colaborar com o "
                    "time e manter serviços. Requer experiência com Python e FastAPI."
                )
            }
        }
    )

    descricao_vaga: str = Field(
        min_length=1,
        description="Texto da descrição de vaga a ser avaliada.",
        examples=["Pessoa desenvolvedora Python com experiência em FastAPI."],
    )

    @field_validator("descricao_vaga")
    @classmethod
    def validar_descricao_nao_vazia(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("O texto da descrição da vaga é obrigatório.")
        return valor

    def to_dto(self) -> AvaliarDescricaoVagaInputDto:
        return AvaliarDescricaoVagaInputDto(descricao_vaga=self.descricao_vaga)


class InformacaoDoAnuncioResponse(BaseModel):
    """Se o anúncio informa um item e com que certeza."""

    informada: bool = Field(description="Verdadeiro quando o anúncio informa o item.")
    certeza: float = Field(ge=0, le=1, description="Certeza da resposta, de 0 a 1.")

    @classmethod
    def from_domain(cls, informacao: InformacaoDoAnuncio) -> "InformacaoDoAnuncioResponse":
        return cls(informada=informacao.informada, certeza=informacao.certeza)


class InformacoesDoAnuncioResponse(BaseModel):
    """O que o anúncio informa sobre senioridade, modalidade e tipo de contrato."""

    senioridade: InformacaoDoAnuncioResponse
    modalidade: InformacaoDoAnuncioResponse
    tipo_de_contrato: InformacaoDoAnuncioResponse


class AvaliacaoDescricaoVagaResponse(BaseModel):
    """Score geral e resultados categóricos da descrição de vaga."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "score": 78,
                "completude": {"score": 75, "nivel": "adequada", "confianca": 0.82},
                "clareza": {"score": 80, "nivel": "clara", "confianca": 0.87},
                "relevancia": {"score": 85, "nivel": "relevante", "confianca": 0.91},
                "inclusao": {"score": 72, "nivel": "inclusiva", "confianca": 0.76},
            }
        }
    )

    score: int = Field(
        ge=0,
        le=100,
        description=(
            "Score geral de 0 a 100: média ponderada das dimensões e dos sinais de alerta; "
            "média simples das quatro dimensões quando não há sinais."
        ),
        examples=[78],
    )
    completude: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da presença das informações essenciais da vaga."
    )
    clareza: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da clareza, organização e ausência de ambiguidades."
    )
    relevancia: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da relação entre o conteúdo e o cargo anunciado."
    )
    inclusao: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da linguagem respeitosa e inclusiva."
    )
    exigencias_proporcionais: ResultadoDimensaoAvaliacaoResponse | None = Field(
        default=None,
        description="Sinal de alerta: nota baixa indica exigências desproporcionais ao cargo.",
    )
    descricao_especifica: ResultadoDimensaoAvaliacaoResponse | None = Field(
        default=None,
        description="Sinal de alerta: nota baixa indica descrição genérica, de modelo.",
    )
    informacoes: InformacoesDoAnuncioResponse | None = Field(
        default=None,
        description="O que o anúncio informa sobre senioridade, modalidade e tipo de contrato.",
    )

    @classmethod
    def from_domain(
        cls,
        avaliacao: AvaliacaoDescricaoVaga,
    ) -> "AvaliacaoDescricaoVagaResponse":
        informacoes = avaliacao.informacoes
        return cls(
            score=avaliacao.score,
            completude=ResultadoDimensaoAvaliacaoResponse.from_domain(
                avaliacao.completude
            ),
            clareza=ResultadoDimensaoAvaliacaoResponse.from_domain(avaliacao.clareza),
            relevancia=ResultadoDimensaoAvaliacaoResponse.from_domain(
                avaliacao.relevancia
            ),
            inclusao=ResultadoDimensaoAvaliacaoResponse.from_domain(avaliacao.inclusao),
            exigencias_proporcionais=(
                ResultadoDimensaoAvaliacaoResponse.from_domain(avaliacao.exigencias_proporcionais)
                if avaliacao.exigencias_proporcionais
                else None
            ),
            descricao_especifica=(
                ResultadoDimensaoAvaliacaoResponse.from_domain(avaliacao.descricao_especifica)
                if avaliacao.descricao_especifica
                else None
            ),
            informacoes=(
                InformacoesDoAnuncioResponse(
                    senioridade=InformacaoDoAnuncioResponse.from_domain(informacoes.senioridade),
                    modalidade=InformacaoDoAnuncioResponse.from_domain(informacoes.modalidade),
                    tipo_de_contrato=InformacaoDoAnuncioResponse.from_domain(informacoes.tipo_de_contrato),
                )
                if informacoes
                else None
            ),
        )


class VersaoExigidaSchema(BaseModel):
    """Versão da tecnologia pedida pela vaga."""

    valor: str = Field(min_length=1, description="Número da versão, por exemplo \"11\".")
    ou_superior: bool = Field(default=False, description="Verdadeiro quando a vaga aceita versão igual ou maior.")


class RequisitoTecnicoSchema(BaseModel):
    """Requisito extraído de uma vaga. Os campos a partir de `importancia` são opcionais."""

    nome: str = Field(description="Nome do requisito técnico.")
    categoria: Literal[
        "TECNOLOGIA",
        "FERRAMENTA",
        "HABILIDADE",
        "METODOLOGIA",
        "OUTRA",
        "BANCO_DE_DADOS",
        "IDIOMA",
        "FORMACAO",
        "CERTIFICACAO",
        "SOFT_SKILL",
        "SETOR",
    ] = Field(description="Categoria do requisito.")
    tipo: Literal["EXPLICITO", "IMPLICITO", "AMBIGUO"] = Field(
        description="Natureza do requisito técnico."
    )
    origem: Literal["DESCRICAO_VAGA", "INTERPRETACAO", "DESCONHECIDA"] = Field(
        default="DESCONHECIDA", description="Origem do requisito, para rastreabilidade."
    )
    importancia: Literal["OBRIGATORIO", "ESPERADO", "DESEJAVEL", "CONTEXTO"] = Field(
        default="ESPERADO", description="Importância do requisito para a vaga."
    )
    importancia_incerta: bool = Field(
        default=True, description="Verdadeiro quando a importância é o padrão e não foi determinada."
    )
    profundidade: Literal["NOCOES", "BASICO", "SOLIDO", "AVANCADO"] | None = Field(
        default=None, description="Profundidade de conhecimento exigida, quando a vaga a indica."
    )
    anos_minimos: int | None = Field(default=None, ge=0, description="Anos de experiência pedidos.")
    versao: VersaoExigidaSchema | None = Field(default=None, description="Versão pedida pela vaga.")
    grupo: str | None = Field(
        default=None, description="Identifica alternativas: um item do grupo cobre o grupo."
    )
    grupo_aberto: bool = Field(
        default=False, description="Verdadeiro para listas de exemplos (\"como X, Y ou similares\")."
    )
    trecho_origem: str | None = Field(default=None, description="Trecho do anúncio que originou o requisito.")
    barreira: bool = Field(
        default=False, description="Verdadeiro para requisito eliminatório declarado (idioma, setor)."
    )
    descritivo: bool = Field(default=False, description="Verdadeiro quando o requisito não nomeia tecnologia.")
    nivel_minimo: Literal["A1", "A2", "B1", "B2", "C1", "C2"] | None = Field(
        default=None,
        description="Nível CEFR mínimo de um idioma, só quando o anúncio o declara (por exemplo, Inglês B2).",
    )

    @classmethod
    def from_domain(cls, requisito: RequisitoTecnico) -> "RequisitoTecnicoSchema":
        versao = requisito.versao
        return cls(
            nome=requisito.nome,
            categoria=requisito.categoria.name,
            tipo=requisito.tipo.name,
            origem=requisito.origem.name,
            importancia=requisito.importancia.name,
            importancia_incerta=requisito.importancia_incerta,
            profundidade=requisito.profundidade.name if requisito.profundidade else None,
            anos_minimos=requisito.anos_minimos,
            versao=VersaoExigidaSchema(valor=versao.valor, ou_superior=versao.ou_superior) if versao else None,
            grupo=requisito.grupo,
            grupo_aberto=requisito.grupo_aberto,
            trecho_origem=requisito.trecho_origem,
            barreira=requisito.barreira,
            descritivo=requisito.descritivo,
            nivel_minimo=requisito.nivel_minimo.value if requisito.nivel_minimo else None,
        )

    def to_domain(self) -> RequisitoTecnico:
        return RequisitoTecnico(
            nome=self.nome,
            categoria=CategoriaRequisitoTecnico[self.categoria],
            tipo=TipoRequisitoTecnico[self.tipo],
            origem=OrigemRequisitoTecnico[self.origem],
            importancia=ImportanciaRequisito[self.importancia],
            importancia_incerta=self.importancia_incerta,
            profundidade=ProfundidadeExigida[self.profundidade] if self.profundidade else None,
            anos_minimos=self.anos_minimos,
            versao=VersaoExigida(self.versao.valor, self.versao.ou_superior) if self.versao else None,
            grupo=self.grupo,
            grupo_aberto=self.grupo_aberto,
            trecho_origem=self.trecho_origem,
            barreira=self.barreira,
            descritivo=self.descritivo,
            nivel_minimo=NivelCefr(self.nivel_minimo) if self.nivel_minimo else None,
        )


class AnaliseVagaSchema(BaseModel):
    """Análise estruturada de uma vaga, devolvida ao cliente e reenviada nos pedidos de sugestão."""

    requisitos: list[RequisitoTecnicoSchema] = Field(description="Requisitos da vaga.")
    ambiguidade: list[str] = Field(
        default_factory=list, description="Pontos ambíguos encontrados na descrição."
    )
    texto_original: str = Field(description="Descrição original da vaga.")
    senioridade: Literal["JUNIOR", "PLENO", "SENIOR"] | None = Field(
        default=None, description="Senioridade da vaga, quando o texto a indica."
    )

    @classmethod
    def from_domain(cls, analise: AnaliseVaga) -> AnaliseVagaSchema:
        return cls(
            requisitos=[RequisitoTecnicoSchema.from_domain(requisito) for requisito in analise.requisitos],
            ambiguidade=list(analise.ambiguidade),
            texto_original=analise.texto_original,
            senioridade=analise.senioridade.name if analise.senioridade else None,
        )

    def to_domain(self) -> AnaliseVaga:
        """Converte para o domínio; levanta ValueError se a análise for inválida."""
        return AnaliseVaga(
            requisitos=tuple(requisito.to_domain() for requisito in self.requisitos),
            ambiguidade=tuple(self.ambiguidade),
            texto_original=self.texto_original,
            senioridade=Senioridade[self.senioridade] if self.senioridade else None,
        )


class AnaliseDaVagaResponse(BaseModel):
    """Análise guardada junto da vaga."""

    analise: AnaliseVagaSchema = Field(description="Análise da vaga.")
    analisada_em: datetime = Field(description="Quando a análise foi feita.")

    @classmethod
    def from_domain(cls, vaga: Vaga) -> "AnaliseDaVagaResponse":
        return cls(analise=AnaliseVagaSchema.from_domain(vaga.analise_vaga), analisada_em=vaga.analisada_em)


class ExtracaoVagaRequest(BaseModel):
    """Payload para ler os dados de uma vaga a partir do link ou do texto, sem persistir nada."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"url": "https://www.linkedin.com/jobs/view/4484559483/"},
        }
    )

    url: str | None = Field(
        default=None,
        max_length=2048,
        description="Link da vaga. O LinkedIn é lido pela versão pública da vaga.",
    )
    texto: str | None = Field(
        default=None,
        max_length=50_000,
        description="Texto da vaga. Quando informado junto com o link, o texto tem prioridade.",
    )

    @model_validator(mode="after")
    def exigir_link_ou_texto(self) -> "ExtracaoVagaRequest":
        if not (self.url and self.url.strip()) and not (self.texto and self.texto.strip()):
            raise ValueError("Informe o link da vaga ou o texto da vaga.")
        return self

    def to_dto(self, usuario_id: str) -> ExtrairDadosVagaInputDto:
        return ExtrairDadosVagaInputDto(usuario_id=usuario_id, url=self.url, texto=self.texto)


class DadosVagaResponse(BaseModel):
    """Rascunho dos dados da vaga lidos do link ou do texto, para a pessoa revisar."""

    cargo: str | None = Field(default=None, description="Título da vaga, quando identificado.")
    empresa: str | None = Field(default=None, description="Empresa que contrata, quando identificada.")
    local: str | None = Field(default=None, description="Local ou modalidade da vaga, quando identificado.")
    descricao: str = Field(description="Descrição original da vaga, sem resumo.")
    url: str | None = Field(default=None, description="Link da vaga, normalizado e sem rastreamento.")
    tipo_contratacao: str | None = Field(default=None, description="Tipo de contratação, quando informado.")
    senioridade: str | None = Field(default=None, description="Senioridade, quando informada.")
    setor: str | None = Field(default=None, description="Setor da empresa, quando informado.")

    @classmethod
    def from_domain(cls, dados: DadosVaga) -> "DadosVagaResponse":
        return cls(
            cargo=dados.cargo,
            empresa=dados.empresa,
            local=dados.local,
            descricao=dados.descricao,
            url=dados.url,
            tipo_contratacao=dados.tipo_contratacao,
            senioridade=dados.senioridade,
            setor=dados.setor,
        )


class DetectarIdiomaRequest(BaseModel):
    """Payload para sugerir o idioma do currículo a partir da descrição da vaga."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"descricao_vaga": "We are looking for a backend engineer."}}
    )

    descricao_vaga: str = Field(
        min_length=1,
        description="Texto da descrição da vaga. Só o início é analisado.",
    )

    @field_validator("descricao_vaga")
    @classmethod
    def validar_descricao_nao_vazia(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("O texto da descrição da vaga é obrigatório.")
        return valor

    def to_dto(self) -> DetectarIdiomaDaVagaInputDto:
        return DetectarIdiomaDaVagaInputDto(descricao_vaga=self.descricao_vaga)


class PreAnalisarVagaRequest(BaseModel):
    """Payload para analisar a descrição da vaga em segundo plano, antes do pedido de adaptação."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"descricao_vaga": "Desenvolvedor Python com experiência em FastAPI."}}
    )

    descricao_vaga: str = Field(
        min_length=1,
        description="Texto completo da descrição da vaga, igual ao que será enviado à adaptação.",
    )

    @field_validator("descricao_vaga")
    @classmethod
    def validar_descricao_nao_vazia(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("O texto da descrição da vaga é obrigatório.")
        return valor

    def to_dto(self, perfil_identificador: str) -> PreAnalisarVagaInputDto:
        return PreAnalisarVagaInputDto(descricao_vaga=self.descricao_vaga, perfil_identificador=perfil_identificador)


class IdiomaDetectadoResponse(BaseModel):
    """Idioma sugerido para o currículo. `detectado` é falso quando valeu o padrão (português)."""

    model_config = ConfigDict(
        json_schema_extra={"example": {"idioma": "en", "confianca": 0.93, "detectado": True}}
    )

    idioma: Literal["pt", "en"] = Field(description="Idioma sugerido para o currículo.")
    confianca: float = Field(ge=0, le=1, description="Confiança da detecção, de 0 a 1.")
    detectado: bool = Field(description="Falso quando a detecção não foi possível e valeu o padrão.")

    @classmethod
    def from_domain(cls, idioma: IdiomaDetectado) -> "IdiomaDetectadoResponse":
        return cls(idioma=idioma.idioma, confianca=idioma.confianca, detectado=idioma.detectado)
