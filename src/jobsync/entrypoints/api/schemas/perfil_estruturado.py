"""Schemas Pydantic para endpoints do domínio de perfil estruturado."""

from __future__ import annotations

import base64

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.completude_do_perfil import TipoDePerguntaDeCompletude
from jobsync.perfil_estruturado.domain.perfil_estruturado import (
    Certificacao,
    Conquista,
    DadosPerfilExtraidos,
    ExperienciaProfissional,
    FormacaoAcademica,
    Idioma,
    NivelIdioma,
    OrigemConquista,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
    TipoExperiencia,
)
from jobsync.shared_kernel.domain.contato import ContatoDoCandidato
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil import (
    AplicarAdicaoDeSkillNoPerfilInputDto,
    AplicarAdicaoDeSkillNoPerfilOutputDto,
    SubstituicaoDeResponsabilidade,
)
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil import (
    AplicarCompletudeNoPerfilInputDto,
    RespostaDeCompletude,
)
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil import (
    AplicarElucidacaoNoPerfilInputDto,
    ItemParaOPerfil,
)
from jobsync.perfil_estruturado.service_layer.importar_perfil_de_pdf.dtos import (
    ImportarPerfilDePdfInputDto,
)
from jobsync.perfil_estruturado.service_layer.salvar_perfil_estruturado.dtos import (
    SalvarPerfilEstruturadoInputDto,
)
from jobsync.perfil_estruturado.service_layer.verificar_conquistas_parecidas.dtos import (
    VerificarConquistasParecidasInputDto,
)


OrigemConquistaSchema = Literal["MANUAL", "RESPOSTA_PERGUNTA", "ELUCIDACAO_ATS"]
OrigemSkillSchema = Literal["INFORMADA", "EXTRAIDA", "ADICIONADA_ATS"]
TipoExperienciaSchema = Literal["EMPREGO", "PROJETO_PESSOAL"]
NivelCefrSchema = Literal["A1", "A2", "B1", "B2", "C1", "C2"]


class SkillRequest(BaseModel):
    """Uma skill da experiência e a origem dela."""

    nome: str = Field(description="Nome da skill ou tecnologia.")
    origem: OrigemSkillSchema = Field(
        default="INFORMADA",
        description=(
            "Origem da skill: informada pelo usuário, extraída de um texto ou adicionada na edição guiada por ATS. "
            "Um texto simples no lugar do objeto vale como informada."
        ),
    )


class SkillResponse(BaseModel):
    """Uma skill da experiência na resposta da API."""

    nome: str = Field(description="Nome da skill ou tecnologia.")
    origem: OrigemSkillSchema = Field(description="Origem da skill.")


class ContatoSchema(BaseModel):
    """Telefone e cidade/UF do cabeçalho do currículo."""

    telefone: str = Field(default="", description="Telefone com DDD, no formato que aparecerá no currículo.")
    cidade: str = Field(default="", description="Cidade de residência.")
    uf: str = Field(default="", description="Sigla da unidade federativa.")

    def para_dominio(self) -> ContatoDoCandidato:
        return ContatoDoCandidato(telefone=self.telefone, cidade=self.cidade, uf=self.uf)

    @classmethod
    def de_dominio(cls, contato: ContatoDoCandidato) -> ContatoSchema:
        return cls(telefone=contato.telefone, cidade=contato.cidade, uf=contato.uf)


class ConquistaRequest(BaseModel):
    """Uma conquista guardada no banco de conquistas da experiência."""

    texto: str = Field(description="Texto da conquista, escrito ou aprovado pelo usuário.")
    origem: OrigemConquistaSchema = Field(
        default="MANUAL",
        description=(
            "Origem da conquista: cadastro manual, resposta às perguntas sobre a vaga ou "
            "elucidação guiada por ATS."
        ),
    )


class ConquistaResponse(BaseModel):
    """Uma conquista do banco de conquistas na resposta da API."""

    texto: str = Field(description="Texto da conquista.")
    origem: OrigemConquistaSchema = Field(description="Origem da conquista.")


class ConquistasParecidasRequest(BaseModel):
    """Texto de uma conquista nova e as conquistas que a tela já tem na experiência."""

    texto: str = Field(description="Texto da conquista nova.")
    conquistas: list[str] = Field(default_factory=list, description="Conquistas já presentes na experiência.")

    def to_dto(self) -> VerificarConquistasParecidasInputDto:
        return VerificarConquistasParecidasInputDto(texto=self.texto, conquistas=tuple(self.conquistas))


class ConquistaAprovadaRequest(BaseModel):
    """Conquista aprovada pelo candidato a partir de uma pergunta sobre a vaga (JOB-0043)."""

    texto: str = Field(description="Texto da conquista, já revisado pelo candidato.")


class ItemElucidadoAprovadoRequest(BaseModel):
    """Item aprovado pelo candidato na edição guiada por ATS (JOB-0049)."""

    destino: Literal["CONQUISTA", "RESPONSABILIDADE", "CONTEXTO", "SKILL"] = Field(
        description="Campo da experiência em que o item entra."
    )
    texto: str = Field(min_length=1, description="Texto do item, já revisado pelo candidato.")
    substitui: str | None = Field(
        default=None,
        description="Texto da responsabilidade ou conquista que o item edita; nulo para adicionar um item novo.",
    )


class AplicarElucidacaoRequest(BaseModel):
    """Itens aprovados a gravar em uma experiência do perfil."""

    itens: list[ItemElucidadoAprovadoRequest] = Field(min_length=1, description="Itens aprovados.")

    def to_dto(self, perfil_identificador: str, experiencia_indice: int) -> AplicarElucidacaoNoPerfilInputDto:
        return AplicarElucidacaoNoPerfilInputDto(
            perfil_identificador=perfil_identificador,
            experiencia_indice=experiencia_indice,
            itens=tuple(ItemParaOPerfil(DestinoDoConteudo[item.destino], item.texto, item.substitui) for item in self.itens),
        )


class RespostaDeCompletudeRequest(BaseModel):
    """O que o candidato respondeu a uma pergunta de completude (JOB-0053)."""

    tipo: Literal["PRODUTOS", "FRAMEWORK_DO_CARGO", "VERSAO_DA_TECNOLOGIA"] = Field(
        description="A pergunta respondida."
    )
    experiencia_indice: int = Field(ge=0, description="Posição da experiência no perfil.")
    resposta: str = Field(min_length=1, description="O que o candidato escreveu; produtos vão separados por vírgula.")
    tecnologia: str | None = Field(default=None, description="A tecnologia da versão; obrigatória nesse tipo.")


class AplicarCompletudeRequest(BaseModel):
    """Respostas que o candidato revisou e mandou gravar no perfil."""

    confirmado: bool = Field(description="O candidato revisou as respostas. Sem `true`, nada é gravado.")
    respostas: list[RespostaDeCompletudeRequest] = Field(min_length=1, description="Respostas a gravar.")

    def to_dto(self, perfil_identificador: str) -> AplicarCompletudeNoPerfilInputDto:
        return AplicarCompletudeNoPerfilInputDto(
            perfil_identificador=perfil_identificador,
            respostas=tuple(
                RespostaDeCompletude(
                    TipoDePerguntaDeCompletude[r.tipo], r.experiencia_indice, r.resposta, r.tecnologia
                )
                for r in self.respostas
            ),
            confirmado=self.confirmado,
        )


class SubstituicaoDeResponsabilidadeRequest(BaseModel):
    """Uma responsabilidade da experiência e a reescrita que o candidato aceitou."""

    original: str = Field(description="Texto atual da responsabilidade na experiência.")
    nova: str = Field(description="Texto reescrito, que só acrescenta a skill ao original.")


class AdicaoDeSkillRequest(BaseModel):
    """A skill adicionada pelo candidato e as reescritas de responsabilidade que ele aceitou (JOB-0050)."""

    skill: str = Field(description="Tecnologia a gravar na experiência e nas tecnologias gerais.")
    substituicoes: list[SubstituicaoDeResponsabilidadeRequest] = Field(
        default_factory=list, description="Reescritas aceitas, uma por responsabilidade."
    )

    def to_dto(self, perfil_identificador: str, experiencia_indice: int) -> AplicarAdicaoDeSkillNoPerfilInputDto:
        return AplicarAdicaoDeSkillNoPerfilInputDto(
            perfil_identificador=perfil_identificador,
            experiencia_indice=experiencia_indice,
            skill=self.skill,
            substituicoes=tuple(SubstituicaoDeResponsabilidade(s.original, s.nova) for s in self.substituicoes),
        )


class ConquistasParecidasResponse(BaseModel):
    """Conquistas existentes que se parecem com a conquista nova."""

    parecidas: list[str] = Field(description="Textos das conquistas parecidas, vazio quando não há.")


class ExperienciaProfissionalRequest(BaseModel):
    """Uma experiência profissional para criação/edição do perfil."""

    empresa: str = Field(description="Nome da empresa onde o profissional trabalhou.")
    cargo: str = Field(description="Cargo ou função exercida na empresa.")
    periodo: str = Field(description="Período de atuação (texto livre, ex: 'Jan 2020 - Dez 2022').")
    descricao: str = Field(
        default="",
        description="Descrição em texto livre (legada); os blocos abaixo a substituem.",
    )
    contexto: str = Field(default="", description="Contexto: a empresa, a área e o papel (opcional).")
    responsabilidades: list[str] = Field(
        default_factory=list,
        description="Principais responsabilidades da experiência (opcional).",
    )
    conquistas: list[ConquistaRequest] = Field(
        default_factory=list,
        description="Principais realizações: o banco de conquistas da experiência (opcional).",
    )
    skills: list[SkillRequest] = Field(
        default_factory=list,
        description="Skills e tecnologias usadas na experiência, cada uma com a origem (opcional).",
    )
    tipo: TipoExperienciaSchema = Field(
        default="EMPREGO",
        description="Emprego ou projeto pessoal; o projeto pessoal é sinalizado e comprimido no currículo.",
    )
    produtos: list[str] = Field(
        default_factory=list,
        description="Produtos e sistemas nomeados da experiência, informados pelo usuário (opcional).",
    )

    @field_validator("skills", mode="before")
    @classmethod
    def _skill_em_texto_vale_como_informada(cls, valor):
        if not isinstance(valor, list):
            return valor
        return [{"nome": item} if isinstance(item, str) else item for item in valor]


class FormacaoAcademicaRequest(BaseModel):
    """Uma formação acadêmica para criação/edição do perfil."""

    instituicao: str = Field(description="Nome da instituição de ensino.")
    curso: str = Field(description="Nome do curso ou formação.")
    periodo: str = Field(description="Período de conclusão ou duração do curso.")


class CertificacaoRequest(BaseModel):
    """Uma certificação profissional para criação/edição do perfil."""

    nome: str = Field(description="Nome da certificação ou credencial.")
    instituicao: str = Field(description="Instituição ou organização emissora.")
    ano: str = Field(description="Ano de obtenção da certificação.")


class IdiomaRequest(BaseModel):
    """Um idioma e nível de proficiência para criação/edição do perfil."""

    idioma: str = Field(description="Nome do idioma (ex: 'Inglês', 'Espanhol').")
    nivel: str = Field(description="Nível de proficiência: BASICO, INTERMEDIARIO, AVANCADO, FLUENTE ou NATIVO.")
    nivel_cefr: NivelCefrSchema | None = Field(
        default=None,
        description="Nível no quadro CEFR (A1 a C2), informado pelo usuário; o sistema não o deduz do nível acima.",
    )


class PerfilEstruturadoRequest(BaseModel):
    """Payload para salvar ou atualizar o perfil estruturado de um usuário."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "perfil_identificador": "adriano.filho",
                "nome_completo": "Adriano Filho",
                "email": "adriano@email.com",
                "linkedin": "https://linkedin.com/in/adrianofilho",
                "resumo_profissional": "Desenvolvedor Python com foco em APIs e arquitetura limpa.",
                "experiencias": [
                    {
                        "empresa": "TechCorp",
                        "cargo": "Desenvolvedor Python",
                        "periodo": "Jan 2022 - Atual",
                        "descricao": "Desenvolvimento de APIs com FastAPI e integrações.",
                    }
                ],
                "formacoes": [
                    {
                        "instituicao": "Universidade Exemplo",
                        "curso": "Ciência da Computação",
                        "periodo": "2016 - 2020",
                    }
                ],
                "certificacoes": [
                    {
                        "nome": "AWS Certified Developer",
                        "instituicao": "Amazon Web Services",
                        "ano": "2023",
                    }
                ],
                "idiomas": [
                    {"idioma": "Inglês", "nivel": "FLUENTE"},
                    {"idioma": "Espanhol", "nivel": "INTERMEDIARIO"},
                ],
                "tecnologias": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            }
        }
    )

    perfil_identificador: str = Field(description="Identificador único do perfil de login.")
    nome_completo: str = Field(description="Nome completo do usuário.")
    email: str = Field(description="Endereço de e-mail do usuário.")
    linkedin: str = Field(description="URL do perfil no LinkedIn.")
    resumo_profissional: str = Field(description="Resumo livre da trajetória profissional.")
    experiencias: list[ExperienciaProfissionalRequest] = Field(
        default_factory=list,
        description="Lista de experiências profissionais.",
    )
    formacoes: list[FormacaoAcademicaRequest] = Field(
        default_factory=list,
        description="Lista de formações acadêmicas.",
    )
    certificacoes: list[CertificacaoRequest] = Field(
        default_factory=list,
        description="Lista de certificações.",
    )
    idiomas: list[IdiomaRequest] = Field(
        default_factory=list,
        description="Lista de idiomas e níveis de proficiência.",
    )
    tecnologias: list[str] = Field(
        default_factory=list,
        description="Lista de tecnologias dominadas pelo usuário.",
    )
    gravar_elucidacoes_no_perfil: bool | None = Field(
        default=None,
        description=(
            "Se o conteúdo novo aprovado na edição guiada por ATS também é gravado no perfil (JOB-0049). "
            "Omitido, mantém o valor salvo (ligado num perfil novo)."
        ),
    )
    titulo_profissional: str = Field(
        default="",
        description="Título sob o nome no currículo, escrito pelo usuário; vazio quando não há.",
    )
    contato: ContatoSchema = Field(
        default_factory=ContatoSchema, description="Telefone e cidade/UF do cabeçalho do currículo."
    )

    def to_dto(self) -> SalvarPerfilEstruturadoInputDto:
        return SalvarPerfilEstruturadoInputDto(
            perfil_identificador=self.perfil_identificador,
            nome_completo=self.nome_completo,
            email=self.email,
            linkedin=self.linkedin,
            resumo_profissional=self.resumo_profissional,
            experiencias=tuple(
                ExperienciaProfissional(
                    empresa=exp.empresa,
                    cargo=exp.cargo,
                    periodo=exp.periodo,
                    descricao=exp.descricao,
                    conquistas=tuple(
                        Conquista(texto=c.texto, origem=OrigemConquista[c.origem]) for c in exp.conquistas
                    ),
                    contexto=exp.contexto,
                    responsabilidades=tuple(exp.responsabilidades),
                    skills=tuple(Skill(s.nome, OrigemSkill[s.origem]) for s in exp.skills),
                    tipo=TipoExperiencia[exp.tipo],
                    produtos=tuple(exp.produtos),
                )
                for exp in self.experiencias
            ),
            formacoes=tuple(
                FormacaoAcademica(
                    instituicao=form.instituicao,
                    curso=form.curso,
                    periodo=form.periodo,
                )
                for form in self.formacoes
            ),
            certificacoes=tuple(
                Certificacao(
                    nome=cert.nome,
                    instituicao=cert.instituicao,
                    ano=cert.ano,
                )
                for cert in self.certificacoes
            ),
            idiomas=tuple(
                Idioma(
                    idioma=idi.idioma,
                    nivel=NivelIdioma[idi.nivel.upper()],
                    nivel_cefr=NivelCefr(idi.nivel_cefr) if idi.nivel_cefr else None,
                )
                for idi in self.idiomas
            ),
            tecnologias=tuple(self.tecnologias),
            gravar_elucidacoes_no_perfil=self.gravar_elucidacoes_no_perfil,
            titulo_profissional=self.titulo_profissional,
            contato=self.contato.para_dominio(),
        )


class PerfilImportarPdfRequest(BaseModel):
    """Payload para importar um rascunho de perfil a partir de um PDF."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "pdf_base64": "JVBERi0xLjQgdGVzdA==",
            }
        }
    )

    pdf_base64: str = Field(description="Conteúdo do PDF do currículo codificado em base64.")

    def to_dto(self) -> ImportarPerfilDePdfInputDto:
        return ImportarPerfilDePdfInputDto(
            pdf_curriculo=base64.b64decode(self.pdf_base64.encode()),
        )


class ExperienciaProfissionalResponse(BaseModel):
    """Representação de uma experiência profissional na resposta da API."""

    empresa: str = Field(description="Nome da empresa onde o profissional trabalhou.")
    cargo: str = Field(description="Cargo ou função exercida na empresa.")
    periodo: str = Field(description="Período de atuação (texto livre).")
    descricao: str = Field(description="Descrição em texto livre (legada).")
    contexto: str = Field(default="", description="Contexto: a empresa, a área e o papel.")
    responsabilidades: list[str] = Field(default_factory=list, description="Principais responsabilidades.")
    conquistas: list[ConquistaResponse] = Field(
        default_factory=list,
        description="Principais realizações: o banco de conquistas da experiência.",
    )
    skills: list[SkillResponse] = Field(
        default_factory=list, description="Skills e tecnologias da experiência, com a origem de cada uma."
    )
    tipo: TipoExperienciaSchema = Field(default="EMPREGO", description="Emprego ou projeto pessoal.")
    produtos: list[str] = Field(default_factory=list, description="Produtos e sistemas nomeados da experiência.")


class FormacaoAcademicaResponse(BaseModel):
    """Representação de uma formação acadêmica na resposta da API."""

    instituicao: str = Field(description="Nome da instituição de ensino.")
    curso: str = Field(description="Nome do curso ou formação.")
    periodo: str = Field(description="Período de conclusão ou duração do curso.")


class CertificacaoResponse(BaseModel):
    """Representação de uma certificação profissional na resposta da API."""

    nome: str = Field(description="Nome da certificação ou credencial.")
    instituicao: str = Field(description="Instituição ou organização emissora.")
    ano: str = Field(description="Ano de obtenção da certificação.")


class IdiomaResponse(BaseModel):
    """Representação de um idioma na resposta da API."""

    idioma: str = Field(description="Nome do idioma.")
    nivel: str = Field(description="Nível de proficiência (BASICO, INTERMEDIARIO, AVANCADO, FLUENTE, NATIVO).")
    nivel_cefr: NivelCefrSchema | None = Field(default=None, description="Nível CEFR informado pelo usuário, se houver.")


class PerfilEstruturadoResponse(BaseModel):
    """Representação do perfil estruturado na resposta da API."""

    perfil_identificador: str | None = Field(
        default=None,
        description="Identificador único do perfil de login (None para rascunho importado).",
    )
    nome_completo: str = Field(description="Nome completo do usuário.")
    email: str = Field(description="Endereço de e-mail do usuário.")
    linkedin: str = Field(description="URL do perfil no LinkedIn.")
    resumo_profissional: str = Field(description="Resumo livre da trajetória profissional.")
    experiencias: list[ExperienciaProfissionalResponse] = Field(
        description="Lista de experiências profissionais.",
    )
    formacoes: list[FormacaoAcademicaResponse] = Field(
        description="Lista de formações acadêmicas.",
    )
    certificacoes: list[CertificacaoResponse] = Field(
        description="Lista de certificações.",
    )
    idiomas: list[IdiomaResponse] = Field(
        description="Lista de idiomas e níveis de proficiência.",
    )
    tecnologias: list[str] = Field(
        description="Lista de tecnologias dominadas pelo usuário.",
    )
    tecnologias_incluidas: list[str] = Field(
        default_factory=list,
        description="Tecnologias que as skills das experiências acrescentaram às gerais ao salvar.",
    )
    gravar_elucidacoes_no_perfil: bool = Field(
        default=True,
        description="Se o conteúdo novo aprovado na edição guiada por ATS também é gravado no perfil.",
    )
    titulo_profissional: str = Field(default="", description="Título sob o nome no currículo; vazio quando não há.")
    contato: ContatoSchema = Field(
        default_factory=ContatoSchema, description="Telefone e cidade/UF do cabeçalho do currículo."
    )

    @classmethod
    def from_dto(
        cls,
        dto: PerfilEstruturado | DadosPerfilExtraidos,
        tecnologias_incluidas: tuple[str, ...] = (),
    ) -> PerfilEstruturadoResponse:
        return cls(
            perfil_identificador=getattr(dto, "perfil_identificador", None),
            nome_completo=dto.nome_completo,
            email=dto.email,
            linkedin=dto.linkedin,
            resumo_profissional=dto.resumo_profissional,
            experiencias=[
                ExperienciaProfissionalResponse(
                    empresa=exp.empresa,
                    cargo=exp.cargo,
                    periodo=exp.periodo,
                    descricao=exp.descricao,
                    contexto=exp.contexto,
                    responsabilidades=list(exp.responsabilidades),
                    conquistas=[
                        ConquistaResponse(texto=c.texto, origem=c.origem.name) for c in exp.conquistas
                    ],
                    skills=[SkillResponse(nome=s.nome, origem=s.origem.name) for s in exp.skills],
                    tipo=exp.tipo.name,
                    produtos=list(exp.produtos),
                )
                for exp in dto.experiencias
            ],
            formacoes=[
                FormacaoAcademicaResponse(
                    instituicao=form.instituicao,
                    curso=form.curso,
                    periodo=form.periodo,
                )
                for form in dto.formacoes
            ],
            certificacoes=[
                CertificacaoResponse(
                    nome=cert.nome,
                    instituicao=cert.instituicao,
                    ano=cert.ano,
                )
                for cert in dto.certificacoes
            ],
            idiomas=[
                IdiomaResponse(
                    idioma=idi.idioma,
                    nivel=idi.nivel.name,
                    nivel_cefr=idi.nivel_cefr.value if idi.nivel_cefr else None,
                )
                for idi in dto.idiomas
            ],
            tecnologias=list(dto.tecnologias),
            tecnologias_incluidas=list(tecnologias_incluidas),
            gravar_elucidacoes_no_perfil=getattr(dto, "gravar_elucidacoes_no_perfil", True),
            titulo_profissional=getattr(dto, "titulo_profissional", ""),
            contato=ContatoSchema.de_dominio(getattr(dto, "contato", ContatoDoCandidato())),
        )


class AdicaoDeSkillNoPerfilResponse(BaseModel):
    """O perfil depois da adição e as reescritas cujo texto original não foi achado na experiência."""

    perfil: PerfilEstruturadoResponse = Field(description="Perfil atualizado (ou sem mudança, com a gravação desligada).")
    substituicoes_nao_encontradas: list[str] = Field(
        default_factory=list,
        description="Textos originais que não estavam na experiência: a skill foi gravada, a reescrita não.",
    )

    @classmethod
    def from_dto(cls, dto: AplicarAdicaoDeSkillNoPerfilOutputDto) -> AdicaoDeSkillNoPerfilResponse:
        return cls(
            perfil=PerfilEstruturadoResponse.from_dto(dto.perfil),
            substituicoes_nao_encontradas=list(dto.substituicoes_nao_encontradas),
        )
