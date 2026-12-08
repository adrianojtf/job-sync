"""Router de domínio de currículo para a API v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from jobsync.entrypoints.api.autorizacao import exigir_perfil_da_requisicao
from jobsync.curriculo import (
    ContextoVaga,
    RascunhoCurriculoAdaptado,
    SecaoCurriculo,
    TipoSecao,
)
from jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga import (
    AdaptarCurriculoParaVagaInputDto,
)
from jobsync.curriculo.service_layer.gerar_pdf_curriculo_revisado import (
    GerarPdfCurriculoRevisado,
    GerarPdfCurriculoRevisadoInputDto,
    GerarPdfCurriculoRevisadoOutputDto,
)
from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.lacuna_da_vaga import LacunaDaVaga
from jobsync.curriculo.service_layer.gerar_perguntas_de_elucidacao import GerarPerguntasDeElucidacaoInputDto
from jobsync.curriculo.service_layer.redigir_elucidacao import RedigirElucidacaoInputDto
from jobsync.curriculo.service_layer.sugerir_texto_de_item import SugerirTextoDeItemInputDto
from jobsync.curriculo.service_layer.identificar_lacunas_da_vaga import (
    IdentificarLacunasDaVagaInputDto,
)
from jobsync.curriculo.service_layer.redigir_conquista_de_lacuna import (
    RedigirConquistaDeLacunaInputDto,
)
from jobsync.curriculo_salvo.service_layer.remover_curriculo_salvo.service import (
    CurriculoSalvoNaoEncontrado,
)
from jobsync.curriculo_salvo.service_layer.salvar_curriculo import SalvarCurriculo
from jobsync.entrypoints.api.curriculo_pre_montado import (
    buscar_perfil_estruturado,
    historico_do_candidato,
    curriculo_do_rascunho_em_edicao,
    resolver_fonte_do_curriculo,
)
from jobsync.entrypoints.api.dependencies import (
    ServiceBuscarCurriculoAdaptadoDep,
    ServiceAdaptarCurriculoDep,
    ServiceAnalisarAtsVagaDep,
    ServiceAuditarCurriculoDep,
    ServiceGerarPerguntasDeCompletudeDep,
    ServiceAvaliarCoerenciaDep,
    ServiceAvaliarExperienciaDep,
    ServiceBuscarPerfilEstruturadoDep,
    ServiceGerarCartaApresentacaoDep,
    ServiceGerarPerguntasDeElucidacaoDep,
    ServiceGerarPdfCurriculoRevisadoDep,
    ServiceIdentificarLacunasDaVagaDep,
    ServiceProporEncaixeDeSkillDep,
    ServiceListarCurriculosSalvosDep,
    ServiceRedigirConquistaDeLacunaDep,
    ServiceRedigirElucidacaoDep,
    ServiceRemoverCurriculoSalvoDep,
    ServiceSalvarCurriculoDep,
    ServiceSugerirAjusteExperienciaAdaptadaDep,
    ServiceSugerirAjusteExperienciaDep,
    ServiceSugerirAjusteSecaoCurriculoDep,
    ServiceSugerirTextoDeItemDep,
)
from jobsync.entrypoints.api.schemas.completude import (
    GerarPerguntasDeCompletudeRequest,
    PerguntasDeCompletudeResponse,
)
from jobsync.entrypoints.api.schemas.curriculo import (
    AdaptarCurriculoRequest,
    AdaptarCurriculoResponse,
    AvaliacaoCoerenciaResponse,
    AvaliacaoExperienciaResponse,
    AuditarCurriculoRequest,
    AuditoriaDoCurriculoResponse,
    AvaliarCoerenciaRequest,
    AvaliarExperienciaRequest,
    AnalisarAtsRequest,
    AnalisarAtsResponse,
    CartaApresentacaoResponse,
    CurriculoRevisadoResponse,
    CurriculoSalvarRequest,
    CurriculoSalvoConteudoResponse,
    CurriculoSalvoResponse,
    CurriculosListagemResponse,
    GerarCartaApresentacaoRequest,
    GerarPdfCurriculoRevisadoRequest,
    RascunhoAdaptadoResponse,
    SugerirAjusteExperienciaAdaptadaRequest,
    SugerirAjusteExperienciaAdaptadaResponse,
    SugerirAjusteExperienciaRequest,
    SugerirAjusteExperienciaResponse,
    SugerirAjusteSecaoRequest,
    SugerirAjusteSecaoResponse,
)
from jobsync.entrypoints.api.schemas.elucidacao import (
    ElucidacaoRequest,
    ItensElucidadosResponse,
    PerguntasDeElucidacaoResponse,
    RedigirElucidacaoRequest,
    SugerirTextoDeItemRequest,
    SugerirTextoDeItemResponse,
)
from jobsync.entrypoints.api.schemas.encaixe_de_skill import EncaixeDeSkillRequest, PropostasDeEncaixeResponse
from jobsync.entrypoints.api.schemas.erro import ProblemaResponse
from jobsync.entrypoints.api.schemas.lacunas import (
    ConquistaRascunhoRequest,
    ConquistaRascunhoResponse,
    LacunasRequest,
    LacunasResponse,
)
from jobsync.vaga import AnaliseVaga

router = APIRouter(tags=["currículos"], dependencies=[Depends(exigir_perfil_da_requisicao)])


@router.post(
    "/experiencias-profissionais/avaliacoes",
    response_model=AvaliacaoExperienciaResponse,
    status_code=status.HTTP_200_OK,
    summary="Avaliar experiência profissional",
    description=(
        "Avalia uma experiência em relação a uma vaga-alvo. "
        "O texto e o resultado não são persistidos nem alterados."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Experiência ou descrição da vaga ausente ou inválida.",
        },
        status.HTTP_502_BAD_GATEWAY: {
            "model": ProblemaResponse,
            "description": "O provedor de avaliação está indisponível.",
        },
    },
)
def avaliar_experiencia(
    body: AvaliarExperienciaRequest,
    service: ServiceAvaliarExperienciaDep,
) -> AvaliacaoExperienciaResponse:
    """Retorna score e categorias estruturadas para uma experiência profissional."""
    avaliacao = service.executar(body.to_dto())
    return AvaliacaoExperienciaResponse.from_domain(avaliacao)


@router.post(
    "/curriculos/auditar",
    response_model=AuditoriaDoCurriculoResponse,
    status_code=status.HTTP_200_OK,
    summary="Auditar o currículo adaptado em edição",
    description=(
        "Aponta as pendências do rascunho (requisito obrigatório sem evidência, nível de idioma, "
        "versão não citada, métrica repetida, voz e tempo misturados e outras). Roda no servidor, "
        "sem IA, para a tela atualizar as pendências a cada edição. Pendência crítica exige o "
        "reconhecimento antes do PDF; pendência de atenção nunca bloqueia. O texto e o resultado "
        "não são persistidos nem vão para log."
    ),
    responses={
        status.HTTP_403_FORBIDDEN: {
            "model": ProblemaResponse,
            "description": "O perfil informado não pertence ao usuário autenticado.",
        },
        status.HTTP_404_NOT_FOUND: {
            "model": ProblemaResponse,
            "description": "O perfil de origem do rascunho não foi encontrado.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": (
                "Perfil, rascunho ou análise da vaga ausente ou inválido, ou rascunho sem "
                "experiências estruturadas (origem em PDF)."
            ),
        },
    },
)
def auditar_curriculo_adaptado(
    body: AuditarCurriculoRequest,
    service: ServiceAuditarCurriculoDep,
) -> AuditoriaDoCurriculoResponse:
    """Devolve as pendências do rascunho em revisão."""
    try:
        pendencias = service.executar(body.to_dto())
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return AuditoriaDoCurriculoResponse.from_domain(pendencias)


@router.post(
    "/curriculos/perguntas-de-completude",
    response_model=PerguntasDeCompletudeResponse,
    status_code=status.HTTP_200_OK,
    summary="Perguntar o que falta no perfil: produtos, framework do cargo atual e versão",
    description=(
        "Devolve as perguntas que completam o perfil: produtos e sistemas nomeados de cada experiência sem "
        "eles, o framework principal do cargo atual e a versão das tecnologias que a vaga pede com versão "
        "e o perfil não cita. Roda no servidor, sem IA. O sistema só pergunta: nada é inferido nem gravado. "
        "A resposta entra no perfil só depois da confirmação do usuário."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemaResponse, "description": "O perfil não foi encontrado."},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Perfil ou análise da vaga ausente ou inválido.",
        },
    },
)
def gerar_perguntas_de_completude(
    body: GerarPerguntasDeCompletudeRequest,
    service: ServiceGerarPerguntasDeCompletudeDep,
) -> PerguntasDeCompletudeResponse:
    """Devolve as perguntas de completude do perfil para a vaga."""
    try:
        perguntas = service.executar(body.to_dto())
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))
    return PerguntasDeCompletudeResponse.from_domain(perguntas)


@router.post(
    "/curriculos/avaliacoes-coerencia",
    response_model=AvaliacaoCoerenciaResponse,
    status_code=status.HTTP_200_OK,
    summary="Avaliar coerência do currículo adaptado",
    description=(
        "Avalia, sob demanda, se o rascunho do currículo adaptado é coerente com o perfil de origem e a "
        "vaga, com scores por seção e por dimensão. O resultado é um aviso: nunca bloqueia a edição, o "
        "salvamento nem a geração do PDF. Mede coerência e sustentação pelo perfil fornecido, sem "
        "verificação factual externa e sem garantia de aprovação. O texto e o resultado não são "
        "persistidos."
    ),
    responses={
        status.HTTP_403_FORBIDDEN: {
            "model": ProblemaResponse,
            "description": "O perfil informado não pertence ao usuário autenticado.",
        },
        status.HTTP_404_NOT_FOUND: {
            "model": ProblemaResponse,
            "description": "O perfil de origem do rascunho não foi encontrado.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": (
                "Perfil, vaga ou rascunho ausente ou inválido, ou rascunho sem experiências "
                "estruturadas (origem em PDF)."
            ),
        },
        status.HTTP_502_BAD_GATEWAY: {
            "model": ProblemaResponse,
            "description": "O provedor de avaliação está indisponível ou não está configurado.",
        },
    },
)
def avaliar_coerencia_curriculo_adaptado(
    body: AvaliarCoerenciaRequest,
    service: ServiceAvaliarCoerenciaDep,
) -> AvaliacaoCoerenciaResponse:
    """Retorna o score geral e os resultados por seção do rascunho em revisão."""
    try:
        avaliacao = service.executar(body.to_dto())
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return AvaliacaoCoerenciaResponse.from_domain(avaliacao)


@router.post(
    "/curriculos",
    response_model=CurriculoSalvoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Salvar currículo",
    description="Salva um currículo PDF na biblioteca de um perfil.",
)
def salvar_curriculo(
    body: CurriculoSalvarRequest,
    service: ServiceSalvarCurriculoDep,
    response: Response,
    request: Request,
) -> CurriculoSalvoResponse:
    """Salva um novo currículo na biblioteca do perfil informado."""
    try:
        salvo = service.executar(body.to_dto())
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    location = f"{request.url.path}/{salvo.id}"
    response.headers["Location"] = location
    return CurriculoSalvoResponse.from_dto(salvo)


@router.get(
    "/curriculos",
    response_model=CurriculosListagemResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar currículos salvos",
    description="Lista todos os currículos salvos de um perfil.",
)
def listar_curriculos(
    perfil_identificador: str,
    service: ServiceListarCurriculosSalvosDep,
) -> CurriculosListagemResponse:
    """Lista os currículos salvos de um perfil."""
    curriculos = service.executar(perfil_identificador)
    return CurriculosListagemResponse.from_dto(curriculos)


@router.get(
    "/curriculos/{id}",
    response_model=CurriculoSalvoResponse,
    status_code=status.HTTP_200_OK,
    summary="Obter currículo",
    description="Retorna os metadados de um currículo salvo.",
)
def obter_curriculo(
    id: str,
    perfil_identificador: str,
    service: ServiceListarCurriculosSalvosDep,
) -> CurriculoSalvoResponse:
    """Retorna um currículo salvo pelo identificador e perfil."""
    curriculos = service.executar(perfil_identificador)
    for curriculo in curriculos:
        if curriculo.id == id:
            return CurriculoSalvoResponse.from_dto(curriculo)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Currículo não encontrado.",
    )


@router.get(
    "/curriculos/{id}/conteudo",
    response_model=CurriculoSalvoConteudoResponse,
    status_code=status.HTTP_200_OK,
    summary="Baixar conteúdo do currículo",
    description="Retorna o PDF de um currículo salvo codificado em base64.",
)
def obter_conteudo_curriculo(
    id: str,
    perfil_identificador: str,
    service: ServiceListarCurriculosSalvosDep,
) -> CurriculoSalvoConteudoResponse:
    """Retorna o conteúdo PDF de um currículo salvo."""
    curriculos = service.executar(perfil_identificador)
    for curriculo in curriculos:
        if curriculo.id == id:
            return CurriculoSalvoConteudoResponse.from_dto(curriculo)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Currículo não encontrado.",
    )


@router.delete(
    "/curriculos/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remover currículo",
    description="Remove um currículo salvo da biblioteca do perfil.",
)
def remover_curriculo(
    id: str,
    perfil_identificador: str,
    service: ServiceRemoverCurriculoSalvoDep,
) -> Response:
    """Remove um currículo salvo pelo identificador e perfil."""
    try:
        service.executar(id, perfil_identificador)
    except CurriculoSalvoNaoEncontrado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Currículo não encontrado.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/cartas-apresentacao",
    response_model=CartaApresentacaoResponse,
    status_code=status.HTTP_200_OK,
    summary="Gerar carta de apresentação",
    description="Gera uma carta de apresentação para uma vaga e currículo/perfil.",
)
def gerar_carta_apresentacao(
    body: GerarCartaApresentacaoRequest,
    adaptar: ServiceAdaptarCurriculoDep,
    gerar: ServiceGerarCartaApresentacaoDep,
    buscar_perfil: ServiceBuscarPerfilEstruturadoDep,
    buscar_adaptado: ServiceBuscarCurriculoAdaptadoDep,
) -> CartaApresentacaoResponse:
    """Gera uma carta de apresentação personalizada para a vaga."""
    fonte = resolver_fonte_do_curriculo(
        body.perfil_identificador,
        body.curriculo_adaptado_id,
        body.pdf_base64,
        buscar_perfil,
        buscar_adaptado,
    )
    try:
        output = adaptar.executar(body.to_dto(curriculo_pre_montado=fonte.curriculo))
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    carta = gerar.executar(
        output.curriculo_adaptado, output.analise_vaga, body.idioma_alvo
    )
    return CartaApresentacaoResponse(carta=carta)


@router.post(
    "/curriculos/{id}/adaptacoes",
    response_model=AdaptarCurriculoResponse,
    status_code=status.HTTP_200_OK,
    summary="Adaptar currículo para vaga",
    description="Gera um currículo adaptado a uma vaga específica. Use ?download=true para receber o PDF em binário.",
)
def adaptar_curriculo(
    id: str,
    body: AdaptarCurriculoRequest,
    service: ServiceAdaptarCurriculoDep,
    gerar_pdf: ServiceGerarPdfCurriculoRevisadoDep,
    buscar_perfil: ServiceBuscarPerfilEstruturadoDep,
    buscar_adaptado: ServiceBuscarCurriculoAdaptadoDep,
    download: bool = False,
) -> AdaptarCurriculoResponse | Response:
    """Adapta o currículo à descrição da vaga e gera o PDF sem revisão (fluxo legado)."""
    fonte = resolver_fonte_do_curriculo(
        body.perfil_identificador,
        None,
        body.pdf_base64,
        buscar_perfil,
        buscar_adaptado,
    )
    try:
        input_dto = body.to_dto(
            curriculo_pre_montado=fonte.curriculo,
            experiencias_profissionais=fonte.experiencias,
            perfil_de_origem=fonte.perfil_de_origem,
        )
        output = service.executar(input_dto)
        pdf = _gerar_pdf_sem_revisao(gerar_pdf, input_dto, output.rascunho)
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    if download:
        return _resposta_pdf(pdf)
    return AdaptarCurriculoResponse.from_dto(output, pdf)


def _gerar_pdf_sem_revisao(
    gerar_pdf: GerarPdfCurriculoRevisado,
    input_dto: AdaptarCurriculoParaVagaInputDto,
    rascunho: RascunhoCurriculoAdaptado,
) -> GerarPdfCurriculoRevisadoOutputDto:
    return gerar_pdf.executar(
        GerarPdfCurriculoRevisadoInputDto(
            rascunho=rascunho,
            idioma_alvo=input_dto.idioma_alvo,
            cargo_alvo=input_dto.cargo_alvo,
            empresa_alvo=input_dto.empresa_alvo,
            data_referencia=input_dto.data_referencia,
            criticas_reconhecidas=True,
        )
    )


def _resposta_pdf(pdf: GerarPdfCurriculoRevisadoOutputDto) -> Response:
    return Response(
        content=pdf.pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{pdf.nome_arquivo.valor}"'
        },
    )


@router.post(
    "/curriculos/lacunas",
    response_model=LacunasResponse,
    status_code=status.HTTP_200_OK,
    summary="Identificar lacunas da vaga",
    description=(
        "Compara a vaga com o perfil estruturado e devolve até 5 temas centrais que o perfil não "
        "sustenta, cada um com uma pergunta. Lista vazia quando não há o que perguntar ou a IA "
        "está indisponível: a geração do currículo nunca depende desta etapa."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Perfil inexistente ou dados da vaga inválidos.",
        },
    },
)
def identificar_lacunas(
    body: LacunasRequest,
    service: ServiceIdentificarLacunasDaVagaDep,
    buscar_perfil: ServiceBuscarPerfilEstruturadoDep,
) -> LacunasResponse:
    """Aponta os temas da vaga que o perfil não mostra, para o candidato responder antes da geração."""
    perfil = buscar_perfil_estruturado(body.perfil_identificador, buscar_perfil)
    try:
        contexto = ContextoVaga(
            descricao_vaga=body.descricao_vaga,
            idioma_alvo=body.idioma_alvo,
            analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original=body.descricao_vaga),
            cargo_alvo=body.cargo_alvo,
            termos_pessoais=(perfil.nome_completo, perfil.email, perfil.linkedin),
        )
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))
    lacunas = service.executar(
        IdentificarLacunasDaVagaInputDto(historico=historico_do_candidato(perfil), contexto=contexto)
    )
    return LacunasResponse.from_dto(lacunas)


@router.post(
    "/curriculos/lacunas/conquista-rascunho",
    response_model=ConquistaRascunhoResponse,
    status_code=status.HTTP_200_OK,
    summary="Redigir a conquista de uma lacuna",
    description=(
        "Transforma o caso que o candidato descreveu em uma conquista, usando só o que ele informou. "
        "Não persiste nada: o candidato revisa e só a conquista aprovada é salva no banco."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ProblemaResponse, "description": "Experiência inexistente."},
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Perfil inexistente ou caso inválido.",
        },
        status.HTTP_502_BAD_GATEWAY: {"model": ProblemaResponse, "description": "IA indisponível."},
    },
)
def redigir_conquista_de_lacuna(
    body: ConquistaRascunhoRequest,
    service: ServiceRedigirConquistaDeLacunaDep,
    buscar_perfil: ServiceBuscarPerfilEstruturadoDep,
) -> ConquistaRascunhoResponse:
    """Redige a conquista da lacuna respondida com Sim, para o candidato revisar."""
    perfil = buscar_perfil_estruturado(body.perfil_identificador, buscar_perfil)
    if body.experiencia_indice >= len(perfil.experiencias):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Experiência não encontrada no perfil."
        )
    try:
        texto = service.executar(
            RedigirConquistaDeLacunaInputDto(
                lacuna=LacunaDaVaga(tema=body.tema, pergunta=body.pergunta),
                caso=body.caso,
                cargo=perfil.experiencias[body.experiencia_indice].cargo,
                idioma_alvo=body.idioma_alvo,
            )
        )
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))
    return ConquistaRascunhoResponse(texto=texto)


_RESPOSTAS_ELUCIDACAO = {
    status.HTTP_422_UNPROCESSABLE_ENTITY: {
        "model": ProblemaResponse,
        "description": "Vaga, achado, experiência ou respostas inválidos.",
    },
    status.HTTP_502_BAD_GATEWAY: {"model": ProblemaResponse, "description": "IA indisponível."},
}


def _entrada_da_elucidacao(body: ElucidacaoRequest):
    """Achado, experiência e contexto do domínio, ou 422 se algum for inválido."""
    try:
        experiencia = body.experiencia.to_domain() if body.experiencia is not None else None
        return body.achado.to_domain(), experiencia, body.contexto_da_vaga()
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))


@router.post(
    "/curriculos/elucidacoes",
    response_model=PerguntasDeElucidacaoResponse,
    status_code=status.HTTP_200_OK,
    summary="Gerar as perguntas de um achado do ATS",
    description=(
        "Devolve as perguntas que o candidato responde para resolver um achado do ATS na experiência "
        "em edição. A pergunta opcional de resultado mensurável só vem para o destino RESPONSABILIDADE. "
        "Não persiste nada."
    ),
    responses=_RESPOSTAS_ELUCIDACAO,
)
def gerar_perguntas_de_elucidacao(
    body: ElucidacaoRequest, service: ServiceGerarPerguntasDeElucidacaoDep
) -> PerguntasDeElucidacaoResponse:
    """Pergunta ao candidato só o que falta para resolver o achado."""
    achado, experiencia, contexto = _entrada_da_elucidacao(body)
    perguntas = service.executar(GerarPerguntasDeElucidacaoInputDto(achado, experiencia, contexto))
    return PerguntasDeElucidacaoResponse.from_dto(perguntas)


@router.post(
    "/curriculos/elucidacoes/rascunhos",
    response_model=ItensElucidadosResponse,
    status_code=status.HTTP_200_OK,
    summary="Redigir os itens de uma elucidação",
    description=(
        "Transforma as respostas do candidato em itens (conquista, responsabilidade, contexto ou skill), "
        "usando só o que ele informou: item com número que ele não informou é descartado. Não persiste "
        "nada: o candidato revisa e só o que ele aprova entra no currículo."
    ),
    responses=_RESPOSTAS_ELUCIDACAO,
)
def redigir_elucidacao(body: RedigirElucidacaoRequest, service: ServiceRedigirElucidacaoDep) -> ItensElucidadosResponse:
    """Redige o conteúdo novo a partir das respostas, para o candidato revisar."""
    achado, experiencia, contexto = _entrada_da_elucidacao(body)
    try:
        itens = service.executar(
            RedigirElucidacaoInputDto(
                achado, experiencia, tuple(resposta.to_domain() for resposta in body.respostas), contexto
            )
        )
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))
    return ItensElucidadosResponse.from_dto(itens)


@router.post(
    "/curriculos/itens/sugestoes",
    response_model=SugerirTextoDeItemResponse,
    status_code=status.HTTP_200_OK,
    summary="Sugerir o texto de uma responsabilidade ou conquista",
    description=(
        "Melhora, via IA, o texto que o candidato escreveu para uma responsabilidade ou conquista, "
        "usando só o que ele informou e o que a experiência já mostra: sugestão com número que ele não "
        "informou é recusada. Não persiste nada: o candidato revisa e decide."
    ),
    responses=_RESPOSTAS_ELUCIDACAO,
)
def sugerir_texto_de_item(
    body: SugerirTextoDeItemRequest, service: ServiceSugerirTextoDeItemDep
) -> SugerirTextoDeItemResponse:
    """Devolve o texto melhorado e o foco usado, para o candidato conferir antes de aplicar."""
    try:
        sugerida = service.executar(
            SugerirTextoDeItemInputDto(
                destino=DestinoDoConteudo[body.destino],
                texto=body.texto,
                requisito=body.requisito,
                experiencia=body.experiencia.to_domain() if body.experiencia is not None else None,
                contexto=body.contexto_da_vaga(),
                refino=body.refino.to_domain(),
            )
        )
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))
    return SugerirTextoDeItemResponse(texto_sugerido=sugerida.valor, foco=sugerida.foco)


@router.post(
    "/curriculos/encaixes-de-skill",
    response_model=PropostasDeEncaixeResponse,
    status_code=status.HTTP_200_OK,
    summary="Propor onde uma skill do ATS cabe nas responsabilidades",
    description=(
        "Para cada experiência marcada, propõe reescrever uma responsabilidade existente para incluir a "
        "tecnologia, sem acrescentar número nem outro fato. A proposta que não só acrescenta a skill ao "
        "texto original é descartada. Não persiste nada: o candidato vê o antes e o depois e aprova."
    ),
    responses=_RESPOSTAS_ELUCIDACAO,
)
def propor_encaixe_de_skill(
    body: EncaixeDeSkillRequest, service: ServiceProporEncaixeDeSkillDep
) -> PropostasDeEncaixeResponse:
    """Devolve as reescritas propostas, no máximo uma por experiência."""
    try:
        entrada = body.to_dto()
        propostas = service.executar(entrada)
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))
    return PropostasDeEncaixeResponse.from_dto(propostas)


@router.post(
    "/curriculos/{id}/rascunhos-adaptados",
    response_model=RascunhoAdaptadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Gerar rascunho do currículo adaptado",
    description=(
        "Adapta o currículo à vaga via IA e devolve o conteúdo organizado por seção "
        "para revisão. Não gera PDF nem persiste o rascunho."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Dados da vaga ou fonte do currículo ausentes ou inválidos.",
        },
    },
)
def gerar_rascunho_adaptado(
    id: str,
    body: AdaptarCurriculoRequest,
    service: ServiceAdaptarCurriculoDep,
    buscar_perfil: ServiceBuscarPerfilEstruturadoDep,
    buscar_adaptado: ServiceBuscarCurriculoAdaptadoDep,
) -> RascunhoAdaptadoResponse:
    """Adapta o currículo à vaga e devolve o rascunho para revisão."""
    fonte = resolver_fonte_do_curriculo(
        body.perfil_identificador,
        body.curriculo_adaptado_id,
        body.pdf_base64,
        buscar_perfil,
        buscar_adaptado,
    )
    try:
        output = service.executar(
            body.to_dto(
                curriculo_pre_montado=fonte.curriculo,
                experiencias_profissionais=fonte.experiencias,
                perfil_de_origem=fonte.perfil_de_origem,
            )
        )
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return RascunhoAdaptadoResponse.from_dto(output)


@router.post(
    "/curriculos-revisados",
    response_model=CurriculoRevisadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Gerar PDF do currículo revisado",
    description=(
        "Gera o PDF a partir do rascunho revisado e confirmado pelo usuário, sem nova "
        "chamada à IA. Use ?download=true para receber o PDF em binário."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Rascunho ou dados da vaga inválidos.",
        },
        status.HTTP_409_CONFLICT: {
            "model": ProblemaResponse,
            "description": (
                "Há pendências críticas e `criticas_reconhecidas` não foi enviado "
                "(código `PENDENCIAS_CRITICAS`)."
            ),
        },
    },
)
def gerar_pdf_curriculo_revisado(
    body: GerarPdfCurriculoRevisadoRequest,
    service: ServiceGerarPdfCurriculoRevisadoDep,
    download: bool = False,
) -> CurriculoRevisadoResponse | Response:
    """Gera o PDF do currículo a partir do conteúdo revisado."""
    try:
        pdf = service.executar(body.to_dto())
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    if download:
        return _resposta_pdf(pdf)
    return CurriculoRevisadoResponse.from_dto(pdf)


_RESPOSTAS_SUGESTAO = {
    status.HTTP_422_UNPROCESSABLE_ENTITY: {
        "model": ProblemaResponse,
        "description": "Texto, seção ou contexto da vaga ausentes ou inválidos.",
    },
    status.HTTP_502_BAD_GATEWAY: {
        "model": ProblemaResponse,
        "description": "O provedor de IA está indisponível.",
    },
}


@router.post(
    "/secoes-curriculo/sugestoes",
    response_model=SugerirAjusteSecaoResponse,
    status_code=status.HTTP_200_OK,
    summary="Sugerir ajuste de uma seção",
    description=(
        "Sugere, via IA, uma nova versão do texto de uma seção (perfil, tecnologias ou "
        "experiências). Com contexto de vaga adapta o texto à vaga; sem ele, melhora a "
        "escrita. Nada é persistido nem alterado."
    ),
    responses=_RESPOSTAS_SUGESTAO,
)
def sugerir_ajuste_secao(
    body: SugerirAjusteSecaoRequest,
    service: ServiceSugerirAjusteSecaoCurriculoDep,
) -> SugerirAjusteSecaoResponse:
    """Devolve o texto sugerido para a seção informada."""
    try:
        secao = SecaoCurriculo(
            tipo=TipoSecao[body.secao.tipo],
            titulo=body.secao.titulo,
            conteudo=body.secao.conteudo,
        )
        contexto = body.contexto_vaga.to_domain() if body.contexto_vaga else None
        if contexto is not None and body.curriculo_atual is not None:
            contexto = body.curriculo_atual.aplicar_ao(contexto)
        sugerida = service.executar(secao, contexto, body.refino.to_domain())
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return SugerirAjusteSecaoResponse(conteudo_sugerido=sugerida.valor.conteudo, foco=sugerida.foco)


@router.post(
    "/experiencias-profissionais/sugestoes",
    response_model=SugerirAjusteExperienciaResponse,
    status_code=status.HTTP_200_OK,
    summary="Sugerir ajuste de uma experiência",
    description=(
        "Sugere, via IA, uma nova descrição (ou os quatro blocos) para uma experiência do perfil, "
        "melhorando a escrita sem vaga-alvo. Para adaptar à vaga, use POST /v1/experiencias-adaptadas/"
        "sugestoes. Cargo, empresa e período não são alterados, e nada é persistido."
    ),
    responses=_RESPOSTAS_SUGESTAO,
)
def sugerir_ajuste_experiencia(
    body: SugerirAjusteExperienciaRequest,
    service: ServiceSugerirAjusteExperienciaDep,
) -> SugerirAjusteExperienciaResponse:
    """Devolve a descrição sugerida para a experiência do perfil informada."""
    try:
        sugerida = service.executar(body.experiencia.to_domain(), body.refino.to_domain())
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return SugerirAjusteExperienciaResponse(
        descricao_sugerida=sugerida.valor.descricao,
        contexto=sugerida.valor.contexto,
        responsabilidades=list(sugerida.valor.responsabilidades),
        conquistas=list(sugerida.valor.conquistas),
        skills=list(sugerida.valor.skills),
        foco=sugerida.foco,
    )


@router.post(
    "/experiencias-adaptadas/sugestoes",
    response_model=SugerirAjusteExperienciaAdaptadaResponse,
    status_code=status.HTTP_200_OK,
    summary="Sugerir ajuste de uma experiência adaptada",
    description=(
        "Sugere, via IA, os quatro blocos novos (contexto, responsabilidades, conquistas e skills) para "
        "uma experiência do currículo adaptado, "
        "partindo dos textos atuais e orientado pela vaga. Cargo, empresa e período não são "
        "alterados, e nada é persistido."
    ),
    responses=_RESPOSTAS_SUGESTAO,
)
def sugerir_ajuste_experiencia_adaptada(
    body: SugerirAjusteExperienciaAdaptadaRequest,
    service: ServiceSugerirAjusteExperienciaAdaptadaDep,
) -> SugerirAjusteExperienciaAdaptadaResponse:
    """Devolve conquistas e contexto sugeridos para a experiência informada."""
    try:
        sugerida = service.executar(
            body.experiencia.to_domain(), body.contexto_vaga.to_domain(), body.refino.to_domain()
        )
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return SugerirAjusteExperienciaAdaptadaResponse(
        conquistas=list(sugerida.valor.conquistas),
        contexto=sugerida.valor.contexto,
        responsabilidades=list(sugerida.valor.responsabilidades),
        skills=list(sugerida.valor.skills),
        foco=sugerida.foco,
    )


@router.post(
    "/curriculos/{id}/analises-ats",
    response_model=AnalisarAtsResponse,
    status_code=status.HTTP_200_OK,
    summary="Analisar aderência ATS",
    description="Analisa a aderência do currículo à vaga sem gerar PDF adaptado.",
)
def analisar_ats(
    id: str,
    body: AnalisarAtsRequest,
    service: ServiceAnalisarAtsVagaDep,
    buscar_perfil: ServiceBuscarPerfilEstruturadoDep,
    buscar_adaptado: ServiceBuscarCurriculoAdaptadoDep,
) -> AnalisarAtsResponse:
    """Retorna nota, requisitos faltantes e sugestões de melhoria ATS."""
    if body.curriculo_em_edicao is not None:
        curriculo, experiencias = curriculo_do_rascunho_em_edicao(body.curriculo_em_edicao, body.idioma_alvo)
    else:
        fonte = resolver_fonte_do_curriculo(
            body.perfil_identificador,
            body.curriculo_adaptado_id,
            body.pdf_base64,
            buscar_perfil,
            buscar_adaptado,
        )
        curriculo, experiencias = fonte.curriculo, ()
    try:
        output = service.executar(body.to_dto(curriculo_pre_montado=curriculo, experiencias=experiencias))
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(erro),
        )
    return AnalisarAtsResponse.from_dto(output)
