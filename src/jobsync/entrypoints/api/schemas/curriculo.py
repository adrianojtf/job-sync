"""Schemas Pydantic para endpoints do domínio de currículo."""

from __future__ import annotations

import base64
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from jobsync.curriculo import (
    AvaliacaoExperiencia,
    CategoriaCompetencia,
    ContextoVaga,
    Curriculo,
    ExperienciaAdaptada,
    ExperienciaParaAvaliacao,
    FocoRefino,
    PedidoRefino,
    RascunhoCurriculoAdaptado,
    TipoSecao,
)
from jobsync.curriculo.domain.avaliacao_coerencia import AvaliacaoCoerencia, AvaliacaoSecao
from jobsync.curriculo.domain.pendencia_do_curriculo import (
    CodigoDePendencia,
    PendenciaDoCurriculo,
    SeveridadeDaPendencia,
)
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.refino import MAXIMO_SUGESTOES_ANTERIORES
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import (
    TITULO_COMPETENCIAS_PADRAO,
    TITULO_EXPERIENCIAS_PADRAO,
    ExperienciaEditada,
)
from jobsync.curriculo.service_layer.sugerir_ajuste_experiencia_adaptada.validator import (
    MENSAGEM_SEM_CONTEUDO,
)
from jobsync.curriculo.service_layer.auditar_curriculo_adaptado import AuditarCurriculoInputDto
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import (
    AvaliarCoerenciaInputDto,
)
from jobsync.curriculo.service_layer.avaliar_experiencia.dtos import (
    AvaliarExperienciaInputDto,
)
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga.dtos import (
    AvaliacaoExperienciaAdaptadaDto,
    AdaptarCurriculoParaVagaInputDto,
    AdaptarCurriculoParaVagaOutputDto,
    StatusAvaliacaoAutomatica,
)
from jobsync.curriculo.service_layer.gerar_pdf_curriculo_revisado import (
    GerarPdfCurriculoRevisadoInputDto,
    GerarPdfCurriculoRevisadoOutputDto,
)
from jobsync.curriculo.service_layer.analisar_ats_vaga.dtos import (
    AnalisarAtsVagaInputDto,
    AnalisarAtsVagaOutputDto,
)
from jobsync.curriculo_salvo import CurriculoSalvo
from jobsync.curriculo_salvo.service_layer.salvar_curriculo.dtos import (
    SalvarCurriculoInputDto,
)
from jobsync.entrypoints.api.schemas.avaliacao import (
    ResultadoDimensaoAvaliacaoResponse,
)
from jobsync.entrypoints.api.schemas.perfil_estruturado import ContatoSchema
from jobsync.entrypoints.api.schemas.vaga import AnaliseVagaSchema, AvaliacaoDescricaoVagaResponse


class CurriculoSalvarRequest(BaseModel):
    """Payload para salvar um currículo PDF na biblioteca de um perfil."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "perfil_identificador": "matheus",
                "nome_referencia": "Curriculo.pdf",
                "pdf_base64": "JVBERi0xLjQgdGVzdA==",
            }
        }
    )

    perfil_identificador: str = Field(description="Identificador único do perfil dono do currículo.")
    nome_referencia: str = Field(description="Nome amigável para o currículo salvo.")
    pdf_base64: str = Field(description="Conteúdo do PDF codificado em base64.")

    def to_dto(self) -> SalvarCurriculoInputDto:
        return SalvarCurriculoInputDto(
            perfil_identificador=self.perfil_identificador,
            nome_referencia=self.nome_referencia,
            pdf_bytes=base64.b64decode(self.pdf_base64.encode()),
        )


class CurriculoSalvoResponse(BaseModel):
    """Representação de um currículo salvo na biblioteca."""

    id: str = Field(description="Identificador único do currículo salvo.")
    perfil_identificador: str = Field(description="Identificador do perfil dono do currículo.")
    nome_referencia: str = Field(description="Nome amigável do currículo salvo.")
    data_upload: datetime = Field(description="Data e hora do upload do currículo.")

    @classmethod
    def from_dto(cls, dto: CurriculoSalvo) -> CurriculoSalvoResponse:
        return cls(
            id=dto.id,
            perfil_identificador=dto.perfil_identificador,
            nome_referencia=dto.nome_referencia,
            data_upload=dto.data_upload,
        )


class CurriculosListagemResponse(BaseModel):
    """Resposta da listagem de currículos salvos de um perfil."""

    items: list[CurriculoSalvoResponse] = Field(description="Currículos salvos.")
    total: int = Field(description="Total de currículos retornados.")

    @classmethod
    def from_dto(cls, curriculos: tuple[CurriculoSalvo, ...]) -> CurriculosListagemResponse:
        return cls(
            items=[CurriculoSalvoResponse.from_dto(c) for c in curriculos],
            total=len(curriculos),
        )


class CurriculoSalvoConteudoResponse(BaseModel):
    """Resposta com o conteúdo PDF de um currículo salvo."""

    id: str = Field(description="Identificador do currículo salvo.")
    nome_referencia: str = Field(description="Nome de referência do currículo.")
    pdf_base64: str = Field(description="Conteúdo do PDF codificado em base64.")

    @classmethod
    def from_dto(cls, dto: CurriculoSalvo) -> CurriculoSalvoConteudoResponse:
        return cls(
            id=dto.id,
            nome_referencia=dto.nome_referencia,
            pdf_base64=base64.b64encode(dto.pdf_bytes).decode(),
        )


class AdaptarCurriculoRequest(BaseModel):
    """Payload para adaptar um currículo a uma vaga específica."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "descricao_vaga": "Desenvolvedor Python com experiência em FastAPI.",
                "idioma_alvo": "pt",
                "cargo_alvo": "Engenheiro de Software",
                "empresa_alvo": "TechCorp",
                "pdf_base64": "JVBERi0xLjQgdGVzdA==",
            }
        }
    )

    descricao_vaga: str = Field(description="Texto completo da descrição da vaga.")
    idioma_alvo: str = Field(description="Idioma de destino do currículo adaptado.")
    cargo_alvo: str = Field(description="Cargo alvo do currículo.")
    empresa_alvo: str = Field(description="Empresa alvo do currículo.")
    pdf_base64: str | None = Field(
        default=None,
        description="Conteúdo do PDF do currículo codificado em base64.",
    )
    perfil_identificador: str | None = Field(
        default=None,
        description=(
            "Identificador do perfil estruturado a usar como currículo (alternativa ao PDF). "
            "Com `curriculo_adaptado_id`, só identifica o dono do currículo adaptado."
        ),
    )
    curriculo_adaptado_id: str | None = Field(
        default=None,
        description=(
            "Currículo adaptado salvo (JOB-0041) a usar como base; exige `perfil_identificador` "
            "e não vale junto com `pdf_base64`. O currículo de origem não é alterado."
        ),
    )
    data_referencia: date | None = Field(
        default=None,
        description="Data de referência para composição do nome do arquivo.",
    )

    def to_dto(
        self,
        curriculo_pre_montado=None,
        experiencias_profissionais: tuple[ExperienciaParaAvaliacao, ...] | None = None,
        perfil_de_origem: PerfilDeOrigem | None = None,
    ) -> AdaptarCurriculoParaVagaInputDto:
        if curriculo_pre_montado is not None:
            pdf_curriculo = None
        elif self.pdf_base64:
            pdf_curriculo = base64.b64decode(self.pdf_base64.encode())
        else:
            raise ValueError("Informe pdf_base64 ou perfil_identificador.")
        return AdaptarCurriculoParaVagaInputDto(
            descricao_vaga=self.descricao_vaga,
            idioma_alvo=self.idioma_alvo,
            cargo_alvo=self.cargo_alvo,
            empresa_alvo=self.empresa_alvo,
            pdf_curriculo=pdf_curriculo,
            curriculo_pre_montado=curriculo_pre_montado,
            data_referencia=self.data_referencia,
            experiencias_profissionais=experiencias_profissionais,
            perfil_de_origem=perfil_de_origem,
        )


class AvaliacaoExperienciaResponse(BaseModel):
    """Score geral e resultados categóricos de uma experiência."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "score": 74,
                "clareza_escrita": {"score": 80, "nivel": "clara", "confianca": 0.84},
                "qualidade_detalhe": {"score": 75, "nivel": "detalhada", "confianca": 0.79},
                "aderencia_vaga": {"score": 70, "nivel": "boa aderencia", "confianca": 0.81},
                "consistencia_textual": {
                    "score": 70,
                    "nivel": "consistente",
                    "confianca": 0.73,
                },
            }
        }
    )

    score: int = Field(
        ge=0,
        le=100,
        description="Média aritmética das quatro dimensões, normalizada de 0 a 100.",
        examples=[74],
    )
    clareza_escrita: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da clareza, organização e legibilidade."
    )
    qualidade_detalhe: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação do nível de detalhe das responsabilidades e resultados descritos."
    )
    aderencia_vaga: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da relevância para a vaga-alvo."
    )
    consistencia_textual: ResultadoDimensaoAvaliacaoResponse = Field(
        description="Avaliação da coerência e sustentação das afirmações pelo próprio texto."
    )

    @classmethod
    def from_domain(
        cls,
        avaliacao: AvaliacaoExperiencia,
    ) -> "AvaliacaoExperienciaResponse":
        return cls(
            score=avaliacao.score,
            clareza_escrita=ResultadoDimensaoAvaliacaoResponse.from_domain(
                avaliacao.clareza_escrita
            ),
            qualidade_detalhe=ResultadoDimensaoAvaliacaoResponse.from_domain(
                avaliacao.qualidade_detalhe
            ),
            aderencia_vaga=ResultadoDimensaoAvaliacaoResponse.from_domain(
                avaliacao.aderencia_vaga
            ),
            consistencia_textual=ResultadoDimensaoAvaliacaoResponse.from_domain(
                avaliacao.consistencia_textual
            ),
        )


class ExperienciaParaAvaliacaoResponse(BaseModel):
    """Experiência adaptada associada a um resultado Jev."""

    cargo: str = Field(description="Cargo original da experiência.")
    empresa: str = Field(description="Empresa original da experiência.")
    periodo: str = Field(description="Período original da experiência.")
    descricao: str = Field(description="Descrição da experiência após adaptação.")

    @classmethod
    def from_domain(cls, dto: ExperienciaParaAvaliacao) -> "ExperienciaParaAvaliacaoResponse":
        return cls(
            cargo=dto.cargo,
            empresa=dto.empresa,
            periodo=dto.periodo,
            descricao=dto.descricao,
        )


class AvaliacaoExperienciaAdaptadaResponse(BaseModel):
    """Status e resultado opcional de avaliação de uma experiência adaptada."""

    experiencia: ExperienciaParaAvaliacaoResponse = Field(
        description="Experiência individual à qual o resultado se refere."
    )
    status: Literal["avaliada", "indisponivel"] = Field(
        description="Indica se a avaliação Jev foi concluída.",
        examples=["avaliada"],
    )
    avaliacao: AvaliacaoExperienciaResponse | None = Field(
        description="Resultado Jev; nulo quando o provedor esteve indisponível.",
    )

    @classmethod
    def from_dto(
        cls, dto: AvaliacaoExperienciaAdaptadaDto
    ) -> "AvaliacaoExperienciaAdaptadaResponse":
        return cls(
            experiencia=ExperienciaParaAvaliacaoResponse.from_domain(dto.experiencia),
            status=dto.status.value,
            avaliacao=(
                AvaliacaoExperienciaResponse.from_domain(dto.avaliacao)
                if dto.avaliacao is not None
                else None
            ),
        )


class AvaliacoesAdaptacaoResponse(BaseModel):
    """Avaliações automáticas produzidas junto com a adaptação do currículo."""

    avaliacao_vaga: AvaliacaoDescricaoVagaResponse | None = Field(
        default=None,
        description="Avaliação automática da vaga; nula se o Jev estiver indisponível.",
    )
    status_avaliacao_vaga: Literal["avaliada", "indisponivel"] | None = Field(
        default=None,
        description="Status da avaliação automática da descrição de vaga.",
    )
    avaliacoes_experiencias: list[AvaliacaoExperienciaAdaptadaResponse] = Field(
        default_factory=list,
        description="Avaliação Jev de cada experiência de um perfil estruturado.",
    )

    @staticmethod
    def _campos_de_avaliacao(dto: AdaptarCurriculoParaVagaOutputDto) -> dict:
        return {
            "avaliacao_vaga": (
                AvaliacaoDescricaoVagaResponse.from_domain(dto.avaliacao_vaga)
                if dto.avaliacao_vaga is not None
                else None
            ),
            "status_avaliacao_vaga": (
                dto.status_avaliacao_vaga.value
                if dto.status_avaliacao_vaga is not None
                else None
            ),
            "avaliacoes_experiencias": [
                AvaliacaoExperienciaAdaptadaResponse.from_dto(resultado)
                for resultado in dto.avaliacoes_experiencias
            ],
        }


class AdaptarCurriculoResponse(AvaliacoesAdaptacaoResponse):
    """Resultado da adaptação de um currículo para uma vaga, já com o PDF (fluxo legado)."""

    nome_arquivo: str = Field(description="Nome padronizado do PDF gerado.")
    pdf_base64: str = Field(description="PDF do currículo adaptado codificado em base64.")
    nome_completo: str = Field(description="Nome completo do candidato extraído do currículo.")

    @classmethod
    def from_dto(
        cls,
        dto: AdaptarCurriculoParaVagaOutputDto,
        pdf: GerarPdfCurriculoRevisadoOutputDto,
    ) -> AdaptarCurriculoResponse:
        return cls(
            nome_arquivo=pdf.nome_arquivo.valor,
            pdf_base64=base64.b64encode(pdf.pdf_bytes).decode(),
            nome_completo=dto.rascunho.nome_completo,
            **cls._campos_de_avaliacao(dto),
        )


TipoSecaoNome = Literal[
    "TECNOLOGIAS", "PERFIL", "EXPERIENCIAS", "FORMACAO", "CERTIFICACOES", "IDIOMAS"
]


class SecaoRascunhoSchema(BaseModel):
    """Seção de texto do rascunho; conteúdo vazio remove a seção do PDF."""

    tipo: TipoSecaoNome = Field(description="Tipo da seção do currículo.")
    titulo: str = Field(description="Título da seção, vindo da adaptação.")
    conteudo: str = Field(description="Conteúdo da seção, editável na revisão.")


class ExperienciaAdaptadaSchema(BaseModel):
    """Experiência adaptada, com conquistas e contexto, no rascunho e nas sugestões de IA.

    Campos desconhecidos são rejeitados: um cliente com o formato antigo (`descricao`) recebe
    422 em vez de ter o conteúdo da experiência ignorado em silêncio.
    """

    model_config = ConfigDict(extra="forbid")

    cargo: str = Field(default="", description="Cargo da experiência.")
    empresa: str = Field(default="", description="Empresa da experiência.")
    periodo: str = Field(default="", description="Período da experiência.")
    conquistas: list[str] = Field(
        default_factory=list, description="Conquistas da experiência, uma por item."
    )
    contexto: str = Field(
        default="", description="Parágrafo de contexto sobre a empresa, a área e o papel."
    )
    responsabilidades: list[str] = Field(
        default_factory=list, description="Principais responsabilidades da experiência, uma por item."
    )
    skills: list[str] = Field(
        default_factory=list, description="Skills e tecnologias da experiência, uma por item."
    )

    @classmethod
    def from_domain(cls, experiencia: ExperienciaAdaptada) -> ExperienciaAdaptadaSchema:
        return cls(
            cargo=experiencia.cargo,
            empresa=experiencia.empresa,
            periodo=experiencia.periodo,
            conquistas=list(experiencia.conquistas),
            contexto=experiencia.contexto,
            responsabilidades=list(experiencia.responsabilidades),
            skills=list(experiencia.skills),
        )

    def como_editada(self) -> ExperienciaEditada:
        """Experiência como o usuário a editou, para o rascunho descartar o que ficou em branco."""
        return (
            self.cargo,
            self.empresa,
            self.periodo,
            self.conquistas,
            self.contexto,
            self.responsabilidades,
            self.skills,
        )

    def to_domain(self) -> ExperienciaAdaptada:
        """Converte para o domínio; levanta ValueError se faltar cargo, empresa ou conteúdo."""
        experiencia = ExperienciaAdaptada.revisada(*self.como_editada())
        if experiencia is None or not experiencia.tem_conteudo:
            raise ValueError(MENSAGEM_SEM_CONTEUDO)
        return experiencia


class CategoriaCompetenciaSchema(BaseModel):
    """Categoria de competências com as suas tags (ex.: Linguagens: Java, Python)."""

    nome: str = Field(description="Nome da categoria, editável pelo usuário.")
    tags: list[str] = Field(description="Tags da categoria; tags vazias e repetidas são descartadas.")

    @classmethod
    def from_domain(cls, categoria: CategoriaCompetencia) -> CategoriaCompetenciaSchema:
        return cls(nome=categoria.nome, tags=list(categoria.tags))


class PendenciaDoCurriculoSchema(BaseModel):
    """Uma pendência da auditoria: o que o usuário precisa conferir antes do PDF."""

    codigo: Literal[
        "OBRIGATORIO_SEM_EVIDENCIA",
        "IDIOMA_ABAIXO_DO_NIVEL",
        "IDIOMA_SEM_NIVEL_CEFR",
        "VERSAO_NAO_CONFIRMADA",
        "METRICA_REPETIDA",
        "RESPONSABILIDADES_CLONADAS",
        "SKILL_SEM_EVIDENCIA",
        "VOZ_OU_TEMPO_MISTURADOS",
        "METRICA_FRACA",
        "PROJETO_PESSOAL_EM_DESTAQUE",
        "PERIODOS_SOBREPOSTOS",
    ] = Field(description="Código estável da regra de auditoria.")
    severidade: Literal["CRITICA", "ATENCAO"] = Field(
        description="Crítica exige o reconhecimento antes do PDF; atenção nunca bloqueia."
    )
    secao: str = Field(description="Parte do currículo a que a pendência se refere.")
    mensagem: str = Field(description="O que foi encontrado.")
    acao: str = Field(description="O que o usuário pode fazer.")

    def to_domain(self) -> PendenciaDoCurriculo:
        return PendenciaDoCurriculo(
            codigo=CodigoDePendencia(self.codigo),
            severidade=SeveridadeDaPendencia(self.severidade),
            secao=self.secao,
            mensagem=self.mensagem,
            acao=self.acao,
        )

    @classmethod
    def from_domain(cls, pendencia: PendenciaDoCurriculo) -> PendenciaDoCurriculoSchema:
        return cls(
            codigo=pendencia.codigo.value,
            severidade=pendencia.severidade.value,
            secao=pendencia.secao,
            mensagem=pendencia.mensagem,
            acao=pendencia.acao,
        )


class AjusteTecnologiaSchema(BaseModel):
    """Troca de tecnologia feita pela IA em uma experiência, para o usuário conferir."""

    indice_experiencia: int = Field(description="Posição da experiência em `experiencias`.")
    cargo: str = Field(description="Cargo da experiência que recebeu a troca.")
    empresa: str = Field(description="Empresa da experiência que recebeu a troca.")
    original: str = Field(description="Tecnologia do perfil substituída.")
    alvo: str = Field(description="Tecnologia equivalente pedida pela vaga.")


class RascunhoCurriculoAdaptadoSchema(BaseModel):
    """Rascunho do currículo adaptado, revisado pelo usuário antes do PDF."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "nome_completo": "Ana Souza",
                "email": "ana@ex.com",
                "linkedin": "https://linkedin.com/in/ana",
                "secoes": [{"tipo": "PERFIL", "titulo": "Perfil", "conteudo": "Engenheira backend."}],
                "experiencias": [
                    {
                        "cargo": "Dev Backend",
                        "empresa": "TechCorp",
                        "periodo": "2022 - Atual",
                        "conquistas": ["Desenvolvi APIs em Angular e Java."],
                        "contexto": "Na TechCorp, atuei no front-end com Angular.",
                    }
                ],
                "titulo_experiencias": "Experiências",
                "ajustes_tecnologia": [
                    {
                        "indice_experiencia": 0,
                        "cargo": "Dev Backend",
                        "empresa": "TechCorp",
                        "original": "React",
                        "alvo": "Angular",
                    }
                ],
            }
        }
    )

    nome_completo: str = Field(description="Nome completo do candidato.")
    email: str = Field(default="", description="E-mail do candidato.")
    linkedin: str = Field(default="", description="LinkedIn do candidato.")
    secoes: list[SecaoRascunhoSchema] = Field(description="Seções de texto do currículo.")
    experiencias: list[ExperienciaAdaptadaSchema] | None = Field(
        default=None,
        description=(
            "Experiências estruturadas; nulo quando a fonte é um PDF "
            "(as experiências vêm na seção EXPERIENCIAS)."
        ),
    )
    titulo_experiencias: str = Field(
        default=TITULO_EXPERIENCIAS_PADRAO,
        description="Título da seção de experiências estruturadas.",
    )
    competencias: list[CategoriaCompetenciaSchema] | None = Field(
        default=None,
        description=(
            "Competências por categoria e tag; nulo quando as tecnologias vêm como "
            "seção de texto TECNOLOGIAS (as duas formas não podem vir juntas)."
        ),
    )
    titulo_competencias: str = Field(
        default=TITULO_COMPETENCIAS_PADRAO,
        description="Título da seção de competências.",
    )
    lacunas_tecnologia: list[str] = Field(
        default_factory=list,
        description=(
            "Tecnologias e ferramentas que a vaga pede e o perfil não mostra (JOB-0044); "
            "não entraram em Competências. Informativo: ignorado na geração do PDF revisado."
        ),
    )
    ajustes_tecnologia: list[AjusteTecnologiaSchema] = Field(
        default_factory=list,
        description=(
            "Trocas de tecnologia feitas pela IA nas experiências (informativo). "
            "Ignorado na geração do PDF revisado."
        ),
    )
    pendencias: list[PendenciaDoCurriculoSchema] = Field(
        default_factory=list,
        description=(
            "Pendências da auditoria (JOB-0053), como a tela as recebeu. Na geração do PDF, as "
            "críticas exigem `criticas_reconhecidas`; nas demais rotas são só informativas."
        ),
    )
    contato: ContatoSchema = Field(
        default_factory=ContatoSchema,
        description="Telefone e cidade/UF do cabeçalho do currículo.",
    )
    titulo: str = Field(
        default="",
        description=(
            "Título sob o nome, derivado do cargo-alvo e editável. O usuário o confirma na revisão; "
            "vazio quando o perfil não sustenta nenhum cargo."
        ),
    )

    @classmethod
    def from_domain(cls, rascunho: RascunhoCurriculoAdaptado) -> RascunhoCurriculoAdaptadoSchema:
        experiencias = rascunho.experiencias or ()
        return cls(
            nome_completo=rascunho.nome_completo,
            email=rascunho.email,
            linkedin=rascunho.linkedin,
            secoes=[
                SecaoRascunhoSchema(
                    tipo=secao.tipo.name, titulo=secao.titulo, conteudo=secao.conteudo
                )
                for secao in rascunho.secoes
            ],
            experiencias=(
                None
                if rascunho.experiencias is None
                else [
                    ExperienciaAdaptadaSchema.from_domain(experiencia)
                    for experiencia in rascunho.experiencias
                ]
            ),
            titulo_experiencias=rascunho.titulo_experiencias,
            competencias=(
                None
                if rascunho.competencias is None
                else [
                    CategoriaCompetenciaSchema.from_domain(categoria)
                    for categoria in rascunho.competencias
                ]
            ),
            titulo_competencias=rascunho.titulo_competencias,
            lacunas_tecnologia=list(rascunho.lacunas_tecnologia),
            pendencias=[PendenciaDoCurriculoSchema.from_domain(p) for p in rascunho.pendencias],
            contato=ContatoSchema.de_dominio(rascunho.contato),
            titulo=rascunho.titulo,
            ajustes_tecnologia=[
                AjusteTecnologiaSchema(
                    indice_experiencia=ajuste.indice_experiencia,
                    cargo=experiencias[ajuste.indice_experiencia].cargo,
                    empresa=experiencias[ajuste.indice_experiencia].empresa,
                    original=ajuste.equivalencia.original,
                    alvo=ajuste.equivalencia.alvo,
                )
                for ajuste in rascunho.ajustes_tecnologia
            ],
        )

    def to_domain(self) -> RascunhoCurriculoAdaptado:
        """Converte para o domínio; levanta ValueError se o rascunho for inválido."""
        return self._revisado().com_pendencias(())

    def to_domain_com_pendencias(self) -> RascunhoCurriculoAdaptado:
        """Como `to_domain`, mas leva as pendências que o cliente recebeu da auditoria."""
        return self._revisado().com_pendencias(p.to_domain() for p in self.pendencias)

    def _revisado(self) -> RascunhoCurriculoAdaptado:
        return RascunhoCurriculoAdaptado.revisado(
            nome_completo=self.nome_completo,
            email=self.email,
            linkedin=self.linkedin,
            secoes=[
                (TipoSecao[secao.tipo], secao.titulo, secao.conteudo)
                for secao in self.secoes
            ],
            experiencias=(
                None
                if self.experiencias is None
                else [experiencia.como_editada() for experiencia in self.experiencias]
            ),
            titulo_experiencias=self.titulo_experiencias,
            competencias=(
                None
                if self.competencias is None
                else [(categoria.nome, categoria.tags) for categoria in self.competencias]
            ),
            titulo_competencias=self.titulo_competencias,
            contato=self.contato.para_dominio(),
            titulo=self.titulo,
        )


class RascunhoAdaptadoResponse(AvaliacoesAdaptacaoResponse):
    """Rascunho adaptado pela IA, ainda sem PDF, para revisão do usuário."""

    rascunho: RascunhoCurriculoAdaptadoSchema = Field(
        description="Conteúdo adaptado, organizado por seção, para revisão."
    )
    analise_vaga: AnaliseVagaSchema = Field(
        description=(
            "Análise da vaga usada na adaptação; o cliente a reenvia nos pedidos de "
            "sugestão para evitar uma nova análise por IA."
        )
    )

    @classmethod
    def from_dto(cls, dto: AdaptarCurriculoParaVagaOutputDto) -> RascunhoAdaptadoResponse:
        return cls(
            rascunho=RascunhoCurriculoAdaptadoSchema.from_domain(dto.rascunho),
            analise_vaga=AnaliseVagaSchema.from_domain(dto.analise_vaga),
            **cls._campos_de_avaliacao(dto),
        )


class GerarPdfCurriculoRevisadoRequest(BaseModel):
    """Payload para gerar o PDF a partir do rascunho revisado e confirmado."""

    rascunho: RascunhoCurriculoAdaptadoSchema = Field(
        description="Rascunho no estado em que o usuário confirmou."
    )
    idioma_alvo: str = Field(description="Idioma de destino do currículo.")
    cargo_alvo: str = Field(description="Cargo alvo (usado no nome do arquivo).")
    empresa_alvo: str = Field(description="Empresa alvo (usada no nome do arquivo).")
    data_referencia: date | None = Field(
        default=None,
        description="Data de referência para composição do nome do arquivo.",
    )

    criticas_reconhecidas: bool = Field(
        default=False,
        description="O usuário escolheu gerar o PDF mesmo com pendências críticas.",
    )

    def to_dto(self) -> GerarPdfCurriculoRevisadoInputDto:
        """Converte para o DTO; levanta ValueError se o rascunho for inválido."""
        return GerarPdfCurriculoRevisadoInputDto(
            rascunho=self.rascunho.to_domain_com_pendencias(),
            criticas_reconhecidas=self.criticas_reconhecidas,
            idioma_alvo=self.idioma_alvo,
            cargo_alvo=self.cargo_alvo,
            empresa_alvo=self.empresa_alvo,
            data_referencia=self.data_referencia,
        )


class CurriculoRevisadoResponse(BaseModel):
    """PDF gerado a partir do rascunho revisado."""

    nome_arquivo: str = Field(description="Nome padronizado do PDF gerado.")
    pdf_base64: str = Field(description="PDF do currículo revisado codificado em base64.")

    @classmethod
    def from_dto(cls, dto: GerarPdfCurriculoRevisadoOutputDto) -> CurriculoRevisadoResponse:
        return cls(
            nome_arquivo=dto.nome_arquivo.valor,
            pdf_base64=base64.b64encode(dto.pdf_bytes).decode(),
        )


class AnalisarAtsRequest(BaseModel):
    """Payload para análise de aderência ATS de um currículo a uma vaga."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "descricao_vaga": "Desenvolvedor Python com experiência em FastAPI.",
                "pdf_base64": "JVBERi0xLjQgdGVzdA==",
            }
        }
    )

    descricao_vaga: str = Field(description="Texto completo da descrição da vaga.")
    pdf_base64: str | None = Field(
        default=None,
        description="Conteúdo do PDF do currículo codificado em base64.",
    )
    perfil_identificador: str | None = Field(
        default=None,
        description=(
            "Identificador do perfil estruturado a usar como currículo (alternativa ao PDF). "
            "Com `curriculo_adaptado_id`, só identifica o dono do currículo adaptado."
        ),
    )
    curriculo_adaptado_id: str | None = Field(
        default=None,
        description="Currículo adaptado salvo (JOB-0041) a analisar; exige `perfil_identificador`.",
    )
    curriculo_em_edicao: RascunhoCurriculoAdaptadoSchema | None = Field(
        default=None,
        description=(
            "Rascunho do currículo adaptado ainda em edição (JOB-0049), analisado sem ser salvo. "
            "Exclusivo com `pdf_base64` e `curriculo_adaptado_id`."
        ),
    )
    idioma_alvo: str = Field(
        default="pt",
        description="Idioma do currículo em edição, que define os rótulos dos blocos de cada experiência.",
    )

    @model_validator(mode="after")
    def _uma_unica_fonte_quando_ha_curriculo_em_edicao(self) -> AnalisarAtsRequest:
        if self.curriculo_em_edicao is not None and (self.pdf_base64 or self.curriculo_adaptado_id):
            raise ValueError("Informe só uma fonte: curriculo_em_edicao, curriculo_adaptado_id ou pdf_base64.")
        return self

    def to_dto(self, curriculo_pre_montado=None, experiencias: tuple[str, ...] = ()) -> AnalisarAtsVagaInputDto:
        if curriculo_pre_montado is not None:
            pdf_curriculo = None
        elif self.pdf_base64:
            pdf_curriculo = base64.b64decode(self.pdf_base64.encode())
        else:
            raise ValueError("Informe pdf_base64 ou perfil_identificador.")
        return AnalisarAtsVagaInputDto(
            descricao_vaga=self.descricao_vaga,
            pdf_curriculo=pdf_curriculo,
            curriculo_pre_montado=curriculo_pre_montado,
            experiencias=experiencias,
        )


class RequisitoFaltanteResponse(BaseModel):
    """Requisito técnico não coberto pelo currículo."""

    nome: str = Field(description="Nome do requisito técnico faltante.")
    categoria: str = Field(description="Categoria do requisito técnico.")
    tipo: str = Field(description="Tipo do requisito técnico (explícito, implícito ou ambíguo).")


class GerarCartaApresentacaoRequest(AdaptarCurriculoRequest):
    """Payload para gerar carta de apresentação."""


class CartaApresentacaoResponse(BaseModel):
    """Texto da carta de apresentação gerada."""

    carta: str = Field(description="Texto da carta de apresentação.")


class AlertaAtsResponse(BaseModel):
    """Aviso fora da nota: idioma não comprovado, soft skill sem evidência ou anos não calculáveis."""

    tipo: str = Field(description="Tipo do alerta.")
    requisito: str = Field(default="", description="Requisito a que o alerta se refere, quando houver.")


class AchadoAtsResponse(BaseModel):
    """Requisito faltante com o destino do conteúdo que o resolve (JOB-0049)."""

    requisito: str = Field(description="Requisito da vaga a que o achado se refere.")
    lacuna_real: bool = Field(description="Verdadeiro sem evidência no currículo; falso é ajuste de redação.")
    destino: Literal["CONQUISTA", "RESPONSABILIDADE", "CONTEXTO", "SKILL"] = Field(
        description="Onde o conteúdo novo cabe na experiência."
    )
    tipo_evidencia: Literal["RESULTADO", "USO"] = Field(
        description="RESULTADO quando algo mudou; USO quando algo foi aplicado."
    )
    indice_experiencia: int | None = Field(
        default=None, description="Posição da experiência alvo no currículo analisado, quando houver."
    )


class AvaliacaoRequisitoResponse(BaseModel):
    """Situação de um requisito da vaga em relação ao currículo."""

    nome: str = Field(description="Nome do requisito.")
    importancia: Literal["OBRIGATORIO", "ESPERADO", "DESEJAVEL", "CONTEXTO"] = Field(
        description="Importância do requisito para a vaga."
    )
    situacao: Literal[
        "COBERTO_COM_EVIDENCIA", "APENAS_CITADO", "ADJACENTE", "PARCIAL", "INCERTO", "AUSENTE"
    ] = Field(description="Situação do requisito no currículo.")
    profundidade_exigida: Literal["NOCOES", "BASICO", "SOLIDO", "AVANCADO"] | None = Field(
        default=None, description="Profundidade de conhecimento exigida pela vaga."
    )
    trecho_de_apoio: str | None = Field(
        default=None, description="Trecho do currículo que sustenta a cobertura."
    )
    via_grupo: bool = Field(
        default=False, description="Verdadeiro quando a cobertura veio de outra alternativa do grupo."
    )


class AnalisarAtsResponse(BaseModel):
    """Resultado da análise de aderência ATS. Os campos após `requisitos_faltantes` são aditivos."""

    nome_completo: str = Field(description="Nome completo do candidato.")
    nota: int | None = Field(
        default=None, description="Nota de aderência (0 a 100); nula quando a análise é inconclusiva."
    )
    requisitos_faltantes: list[RequisitoFaltanteResponse] = Field(
        default_factory=list,
        description="Requisitos técnicos explícitos não cobertos pelo currículo.",
    )
    sugestoes: list[str] = Field(
        default_factory=list,
        description="Sugestões de melhoria para aumentar a aderência.",
    )
    ajustes_de_redacao: list[str] = Field(
        default_factory=list,
        description="Sugestões para requisitos com experiência relacionada: torná-la explícita no currículo.",
    )
    lacunas: list[str] = Field(
        default_factory=list,
        description="Requisitos sem evidência no currículo: lacuna real, nada a reescrever.",
    )
    faixa: Literal["ALTA", "MEDIA", "BAIXA", "MUITO_BAIXA"] | None = Field(
        default=None, description="Faixa da nota."
    )
    inconclusiva: bool = Field(
        default=False, description="Verdadeiro quando não há requisitos avaliáveis e não há nota."
    )
    anos_calculados: float | None = Field(
        default=None, description="Anos de experiência em desenvolvimento calculados pelas datas do currículo."
    )
    alertas: list[AlertaAtsResponse] = Field(default_factory=list, description="Avisos fora da nota.")
    avaliacoes: list[AvaliacaoRequisitoResponse] = Field(
        default_factory=list, description="Situação de cada requisito avaliado."
    )
    achados: list[AchadoAtsResponse] = Field(
        default_factory=list,
        description="Achados com destino, tipo de evidência e experiência alvo (JOB-0049).",
    )

    @classmethod
    def from_dto(cls, dto: AnalisarAtsVagaOutputDto) -> AnalisarAtsResponse:
        resultado = dto.resultado_ats
        return cls(
            nome_completo=dto.curriculo.nome_completo,
            nota=resultado.nota,
            requisitos_faltantes=[
                RequisitoFaltanteResponse(
                    nome=req.nome,
                    categoria=req.categoria.name,
                    tipo=req.tipo.name,
                )
                for req in resultado.requisitos_faltantes
            ],
            sugestoes=list(dto.sugestoes),
            ajustes_de_redacao=list(dto.ajustes_de_redacao),
            lacunas=list(dto.lacunas),
            faixa=resultado.faixa.name if resultado.faixa else None,
            inconclusiva=resultado.inconclusiva,
            anos_calculados=resultado.anos_calculados,
            alertas=[AlertaAtsResponse(tipo=a.tipo, requisito=a.requisito) for a in resultado.alertas],
            avaliacoes=[
                AvaliacaoRequisitoResponse(
                    nome=avaliacao.requisito.nome,
                    importancia=avaliacao.requisito.importancia.name,
                    situacao=avaliacao.situacao.name,
                    profundidade_exigida=(
                        avaliacao.requisito.profundidade.name if avaliacao.requisito.profundidade else None
                    ),
                    trecho_de_apoio=avaliacao.trecho_de_apoio,
                    via_grupo=avaliacao.via_grupo,
                )
                for avaliacao in resultado.avaliacoes
            ],
            achados=[
                AchadoAtsResponse(
                    requisito=achado.requisito,
                    lacuna_real=achado.lacuna_real,
                    destino=achado.destino.name,
                    tipo_evidencia=achado.tipo_evidencia.name,
                    indice_experiencia=achado.indice_experiencia,
                )
                for achado in dto.achados
            ],
        )


class ExperienciaParaAvaliacaoRequest(BaseModel):
    """Dados de uma experiência profissional para avaliação sob demanda."""

    cargo: str = Field(
        default="",
        description="Cargo associado à experiência, quando disponível.",
        examples=["Pessoa desenvolvedora backend"],
    )
    empresa: str = Field(
        default="",
        description="Empresa associada à experiência, quando disponível.",
        examples=["TechCorp"],
    )
    periodo: str = Field(
        default="",
        description="Período da experiência, quando disponível.",
        examples=["2022-2025"],
    )
    descricao: str = Field(
        default="",
        description="Texto individual da experiência profissional (livre, quando não há blocos).",
        examples=["Desenvolvi APIs internas e reduzi o tempo de processamento."],
    )
    contexto: str = Field(default="", description="Contexto: a empresa, a área e o papel (opcional).")
    responsabilidades: list[str] = Field(
        default_factory=list, description="Principais responsabilidades, uma por item (opcional)."
    )
    conquistas: list[str] = Field(
        default_factory=list, description="Principais realizações, uma por item (opcional)."
    )
    skills: list[str] = Field(
        default_factory=list, description="Skills e tecnologias da experiência (opcional)."
    )

    @model_validator(mode="after")
    def validar_ao_menos_um_conteudo(self) -> "ExperienciaParaAvaliacaoRequest":
        if not self.to_domain().texto_completo:
            raise ValueError("O texto da experiência profissional é obrigatório.")
        return self

    def to_domain(self) -> ExperienciaParaAvaliacao:
        return ExperienciaParaAvaliacao(
            descricao=self.descricao,
            cargo=self.cargo,
            empresa=self.empresa,
            periodo=self.periodo,
            conquistas=tuple(c.strip() for c in self.conquistas if c.strip()),
            contexto=self.contexto,
            responsabilidades=tuple(r.strip() for r in self.responsabilidades if r.strip()),
            skills=tuple(skill.strip() for skill in self.skills if skill.strip()),
        )


class AvaliarExperienciaRequest(BaseModel):
    """Payload para avaliar uma experiência em relação a uma vaga-alvo."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "experiencia": {
                    "cargo": "Pessoa desenvolvedora backend",
                    "empresa": "TechCorp",
                    "periodo": "2022-2025",
                    "descricao": "Desenvolvi APIs internas e reduzi o tempo de processamento.",
                },
                "descricao_vaga": "Vaga para pessoa desenvolvedora Python com FastAPI.",
            }
        }
    )

    experiencia: ExperienciaParaAvaliacaoRequest = Field(
        description="Experiência profissional individual a ser avaliada."
    )
    descricao_vaga: str = Field(
        min_length=1,
        description="Descrição da vaga usada como contexto para avaliar aderência.",
        examples=["Vaga para pessoa desenvolvedora Python com FastAPI."],
    )

    @field_validator("descricao_vaga")
    @classmethod
    def validar_vaga_nao_vazia(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("A descrição da vaga-alvo é obrigatória.")
        return valor

    def to_dto(self) -> AvaliarExperienciaInputDto:
        return AvaliarExperienciaInputDto(
            experiencia=self.experiencia.to_domain(),
            descricao_vaga=self.descricao_vaga,
        )


class AuditarCurriculoRequest(BaseModel):
    """Payload para auditar o rascunho em edição: local, síncrono e sem IA."""

    perfil_identificador: str = Field(
        min_length=1,
        description="Perfil estruturado de origem do rascunho, lido no servidor como base de evidência.",
        examples=["perfil-1"],
    )
    idioma_alvo: str = Field(default="pt", description="Idioma do rascunho.")
    curriculo_em_edicao: RascunhoCurriculoAdaptadoSchema = Field(
        description="Rascunho como está na tela de revisão. Precisa ter experiências estruturadas."
    )
    analise_vaga: AnaliseVagaSchema = Field(
        description="Análise da vaga devolvida na adaptação; o cliente a reenvia para evitar nova análise por IA."
    )
    data_referencia: date | None = Field(
        default=None, description="Data usada como 'hoje' nos períodos em andamento; padrão: a data do servidor."
    )

    def to_dto(self) -> AuditarCurriculoInputDto:
        """Converte para o DTO; levanta ValueError se o rascunho ou a análise forem inválidos."""
        return AuditarCurriculoInputDto(
            perfil_identificador=self.perfil_identificador,
            rascunho=self.curriculo_em_edicao.to_domain(),
            analise_vaga=self.analise_vaga.to_domain(),
            data_referencia=self.data_referencia,
        )


class AuditoriaDoCurriculoResponse(BaseModel):
    """Pendências do rascunho, para a tela atualizar a cada edição."""

    pendencias: list[PendenciaDoCurriculoSchema] = Field(description="Pendências, as críticas primeiro.")
    criticas: int = Field(description="Quantas pendências exigem o reconhecimento antes do PDF.")
    atencao: int = Field(description="Quantas pendências são só avisos.")

    @classmethod
    def from_domain(cls, pendencias: tuple[PendenciaDoCurriculo, ...]) -> AuditoriaDoCurriculoResponse:
        criticas = sum(1 for p in pendencias if p.severidade == SeveridadeDaPendencia.CRITICA)
        return cls(
            pendencias=[PendenciaDoCurriculoSchema.from_domain(p) for p in pendencias],
            criticas=criticas,
            atencao=len(pendencias) - criticas,
        )


class AvaliarCoerenciaRequest(BaseModel):
    """Payload para avaliar a coerência do rascunho do currículo adaptado em revisão."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "perfil_identificador": "perfil-1",
                "descricao_vaga": "Vaga para pessoa desenvolvedora Python com FastAPI.",
                "idioma_alvo": "pt",
                "curriculo_em_edicao": {
                    "nome_completo": "Ana Souza",
                    "email": "ana@ex.com",
                    "linkedin": "",
                    "secoes": [{"tipo": "PERFIL", "titulo": "Perfil", "conteudo": "Engenheira backend."}],
                    "experiencias": [
                        {
                            "cargo": "Dev Backend",
                            "empresa": "TechCorp",
                            "periodo": "2022 - Atual",
                            "conquistas": ["Reduzi o tempo de resposta das APIs em 40%."],
                            "contexto": "",
                        }
                    ],
                },
            }
        }
    )

    perfil_identificador: str = Field(
        min_length=1,
        description="Perfil estruturado de origem do rascunho, lido no servidor como base de comparação.",
        examples=["perfil-1"],
    )
    descricao_vaga: str = Field(
        min_length=1,
        description="Descrição da vaga usada como contexto para avaliar aderência.",
        examples=["Vaga para pessoa desenvolvedora Python com FastAPI."],
    )
    idioma_alvo: str = Field(
        default="pt",
        description="Idioma do rascunho, que define os rótulos dos blocos de cada experiência.",
    )
    curriculo_em_edicao: RascunhoCurriculoAdaptadoSchema = Field(
        description=(
            "Rascunho como está na tela de revisão, com as edições ainda não salvas. "
            "Precisa ter experiências estruturadas (origem em perfil estruturado)."
        )
    )

    @field_validator("descricao_vaga")
    @classmethod
    def validar_vaga_nao_vazia(cls, valor: str) -> str:
        if not valor.strip():
            raise ValueError("A descrição da vaga é obrigatória.")
        return valor

    def to_dto(self) -> AvaliarCoerenciaInputDto:
        """Converte para o DTO; levanta ValueError se o rascunho for inválido."""
        return AvaliarCoerenciaInputDto(
            perfil_identificador=self.perfil_identificador,
            descricao_vaga=self.descricao_vaga,
            idioma_alvo=self.idioma_alvo,
            rascunho=self.curriculo_em_edicao.to_domain(),
        )


class AvaliacaoSecaoCoerenciaResponse(BaseModel):
    """Resultado de uma seção do rascunho: scores por dimensão e ações sugeridas de revisão."""

    tipo: Literal["resumo", "experiencia", "competencias", "rascunho_inteiro"] = Field(
        description="Tipo da seção avaliada.", examples=["experiencia"]
    )
    rotulo: str = Field(
        description="Nome da seção para o usuário.", examples=["Experiência: Dev Backend na TechCorp"]
    )
    score: int = Field(
        ge=0, le=100, description="Média das dimensões da seção, de 0 a 100.", examples=[72]
    )
    sinalizada: bool = Field(
        description=(
            "Se a seção pede revisão: score abaixo do limite de atenção, confiança baixa ou "
            "experiência sem correspondência no perfil. É um aviso, nunca bloqueia nada."
        )
    )
    dimensoes: dict[str, ResultadoDimensaoAvaliacaoResponse] = Field(
        description=(
            "Resultado por dimensão (fidelidade_perfil, plausibilidade_conquistas, aderencia_vaga, "
            "coerencia_interna, consistencia_idioma). Só as que cabem ao tipo da seção."
        )
    )
    acoes_sugeridas: list[str] = Field(
        description="Ações de revisão em texto fixo, uma por dimensão fraca; vazia se a seção não foi sinalizada."
    )

    @classmethod
    def from_domain(cls, secao: AvaliacaoSecao) -> AvaliacaoSecaoCoerenciaResponse:
        return cls(
            tipo=secao.tipo.value,
            rotulo=secao.rotulo,
            score=secao.score,
            sinalizada=secao.sinalizada,
            dimensoes={
                dimensao.value: ResultadoDimensaoAvaliacaoResponse.from_domain(resultado)
                for dimensao, resultado in secao.dimensoes.items()
            },
            acoes_sugeridas=list(secao.acoes_sugeridas),
        )


class AvaliacaoCoerenciaResponse(BaseModel):
    """Score geral e resultados por seção da avaliação de coerência do rascunho."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "score_geral": 78,
                "secoes": [
                    {
                        "tipo": "resumo",
                        "rotulo": "Resumo",
                        "score": 85,
                        "sinalizada": False,
                        "dimensoes": {
                            "fidelidade_perfil": {"score": 90, "nivel": "fiel", "confianca": 0.82},
                            "aderencia_vaga": {"score": 80, "nivel": "boa aderencia", "confianca": 0.77},
                        },
                        "acoes_sugeridas": [],
                    }
                ],
            }
        }
    )

    score_geral: int = Field(
        ge=0, le=100, description="Média dos scores das seções, de 0 a 100.", examples=[78]
    )
    secoes: list[AvaliacaoSecaoCoerenciaResponse] = Field(
        description="Uma entrada por seção avaliada, na ordem: resumo, experiências, competências e rascunho inteiro."
    )

    @classmethod
    def from_domain(cls, avaliacao: AvaliacaoCoerencia) -> AvaliacaoCoerenciaResponse:
        return cls(
            score_geral=avaliacao.score_geral,
            secoes=[AvaliacaoSecaoCoerenciaResponse.from_domain(secao) for secao in avaliacao.secoes],
        )


class ContextoVagaSchema(BaseModel):
    """Contexto da vaga-alvo; presente na revisão do currículo adaptado, ausente em Meu perfil."""

    descricao_vaga: str = Field(description="Texto completo da descrição da vaga.")
    idioma_alvo: str = Field(description="Idioma de destino do currículo (pt ou en).")
    analise_vaga: AnaliseVagaSchema = Field(
        description="Análise da vaga devolvida junto com o rascunho."
    )
    cargo_alvo: str = Field(
        default="", description="Cargo-alvo (título da vaga); orienta a ênfase da sugestão."
    )

    def to_domain(self) -> ContextoVaga:
        """Converte para o domínio; levanta ValueError se o contexto for inválido."""
        return ContextoVaga(
            descricao_vaga=self.descricao_vaga,
            idioma_alvo=self.idioma_alvo,
            analise_vaga=self.analise_vaga.to_domain(),
            cargo_alvo=self.cargo_alvo,
        )


class PedidoRefinoSchema(BaseModel):
    """Histórico do campo na tela: cada tentativa muda o foco e não repete as anteriores."""

    tentativa: int = Field(default=1, ge=1, description="Número do pedido para o mesmo campo, a partir de 1.")
    sugestoes_anteriores: list[str] = Field(
        default_factory=list,
        max_length=MAXIMO_SUGESTOES_ANTERIORES,
        description="Últimas sugestões já mostradas para o campo, para a IA não repeti-las.",
    )

    def to_domain(self) -> PedidoRefino:
        return PedidoRefino(
            tentativa=self.tentativa, sugestoes_anteriores=tuple(self.sugestoes_anteriores)
        )


def _campo_refino():
    return Field(
        default_factory=PedidoRefinoSchema,
        description="Tentativa e sugestões anteriores; sem ele, vale a primeira tentativa.",
    )


def _campo_foco():
    return Field(description="Foco usado nesta sugestão, em rodízio pela tentativa.")


class CurriculoAtualSchema(BaseModel):
    """Experiências e competências como estão na revisão, com as edições ainda não salvas."""

    experiencias: list[ExperienciaAdaptadaSchema] = Field(
        default_factory=list, description="Experiências atuais, na ordem da revisão."
    )
    competencias: list[CategoriaCompetenciaSchema] = Field(
        default_factory=list, description="Categorias de competências atuais com as suas tags."
    )

    def aplicar_ao(self, contexto: ContextoVaga) -> ContextoVaga:
        """Contexto com este currículo; levanta ValueError se uma experiência for inválida."""
        categorias = (CategoriaCompetencia.revisada(c.nome, c.tags) for c in self.competencias)
        return contexto.com_curriculo_atual(
            experiencias=tuple(experiencia.to_domain() for experiencia in self.experiencias),
            competencias=tuple(categoria for categoria in categorias if categoria is not None),
        )


class SugerirAjusteSecaoRequest(BaseModel):
    """Pedido de sugestão de IA para uma seção de texto, a partir do texto atual do campo."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "secao": {"tipo": "PERFIL", "titulo": "Perfil", "conteudo": "Engenheira backend."}
            }
        }
    )

    secao: SecaoRascunhoSchema = Field(description="Seção com o texto atual, incluindo edições.")
    contexto_vaga: ContextoVagaSchema | None = Field(
        default=None,
        description="Contexto da vaga; sem ele, a IA apenas melhora a escrita.",
    )
    curriculo_atual: CurriculoAtualSchema | None = Field(
        default=None,
        description=(
            "Experiências e competências atuais da revisão; o resumo (PERFIL) é refeito a partir "
            "delas. Só vale junto com `contexto_vaga`."
        ),
    )
    refino: PedidoRefinoSchema = _campo_refino()


class SugerirAjusteSecaoResponse(BaseModel):
    """Texto sugerido para a seção; nada é alterado ou persistido."""

    conteudo_sugerido: str = Field(description="Nova versão do conteúdo da seção.")
    foco: FocoRefino = _campo_foco()


class SugerirAjusteExperienciaRequest(BaseModel):
    """Pedido de sugestão de IA para uma experiência do perfil, a partir da descrição atual.

    Sem vaga: a IA só melhora a escrita. Com vaga, use POST /v1/experiencias-adaptadas/sugestoes.
    Campos desconhecidos (como `contexto_vaga`) são rejeitados em vez de ignorados.
    """

    model_config = ConfigDict(extra="forbid")

    experiencia: ExperienciaParaAvaliacaoRequest = Field(
        description="Experiência com a descrição atual, incluindo edições."
    )
    refino: PedidoRefinoSchema = _campo_refino()


class SugerirAjusteExperienciaResponse(BaseModel):
    """Descrição ou blocos sugeridos; cargo, empresa e período não são alterados."""

    descricao_sugerida: str = Field(description="Nova versão da descrição da experiência.")
    contexto: str = Field(default="", description="Contexto sugerido, quando a experiência tem blocos.")
    responsabilidades: list[str] = Field(default_factory=list, description="Responsabilidades sugeridas.")
    conquistas: list[str] = Field(default_factory=list, description="Principais realizações sugeridas.")
    skills: list[str] = Field(default_factory=list, description="Skills sugeridas.")
    foco: FocoRefino = _campo_foco()


class SugerirAjusteExperienciaAdaptadaRequest(BaseModel):
    """Pedido de sugestão de IA para as conquistas e o contexto de uma experiência, com a vaga."""

    experiencia: ExperienciaAdaptadaSchema = Field(
        description="Experiência com as conquistas e o contexto atuais, incluindo edições."
    )
    contexto_vaga: ContextoVagaSchema = Field(
        description="Vaga que orienta a sugestão: descrição, idioma e análise devolvida com o rascunho."
    )
    refino: PedidoRefinoSchema = _campo_refino()


class SugerirAjusteExperienciaAdaptadaResponse(BaseModel):
    """Os quatro blocos sugeridos; cargo, empresa e período não são alterados."""

    conquistas: list[str] = Field(description="Conquistas sugeridas, uma por item.")
    contexto: str = Field(description="Contexto sugerido.")
    responsabilidades: list[str] = Field(default_factory=list, description="Responsabilidades sugeridas.")
    skills: list[str] = Field(default_factory=list, description="Skills sugeridas.")
    foco: FocoRefino = _campo_foco()
