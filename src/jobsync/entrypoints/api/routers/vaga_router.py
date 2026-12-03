"""Router de domínio de vaga para a API v1."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status

from jobsync.entrypoints.api.autorizacao import exigir_perfil_da_requisicao
from jobsync.entrypoints.api.dependencies import (
    ServiceAvaliarDescricaoVagaDep,
    ServiceAnalisarVagaCapturadaDep,
    ServiceCapturarVagaDep,
    ServiceDetectarIdiomaDaVagaDep,
    ServiceExcluirVagaCapturadaDep,
    ServiceExtrairDadosVagaDep,
    LimitadorPreAnaliseVagaDep,
    ServiceListarVagasCapturadasDep,
    ServiceObterAnaliseDaVagaDep,
    ServicePreAnalisarVagaDep,
    UsuarioAutenticadoDep,
)
from jobsync.entrypoints.api.schemas.erro import ProblemaResponse
from jobsync.entrypoints.api.schemas.vaga import (
    AvaliacaoDescricaoVagaResponse,
    AnaliseDaVagaResponse,
    AvaliarDescricaoVagaRequest,
    DadosVagaResponse,
    DetectarIdiomaRequest,
    ExtracaoVagaRequest,
    IdiomaDetectadoResponse,
    PreAnalisarVagaRequest,
    VagaCapturarRequest,
    VagaResponse,
    VagasListagemResponse,
)
from jobsync.vaga.service_layer.analisar_vaga_capturada import AnalisarVagaCapturadaInputDto
from jobsync.vaga.service_layer.excluir_vaga_capturada import ExcluirVagaCapturadaInputDto
from jobsync.vaga.service_layer.obter_analise_da_vaga import ObterAnaliseDaVagaInputDto

router = APIRouter(tags=["vagas"], dependencies=[Depends(exigir_perfil_da_requisicao)])


@router.post(
    "/vagas/avaliacoes",
    response_model=AvaliacaoDescricaoVagaResponse,
    status_code=status.HTTP_200_OK,
    summary="Avaliar descrição de vaga",
    description=(
        "Avalia completude, clareza, relevância e linguagem inclusiva. "
        "A operação não persiste o texto nem bloqueia outros fluxos."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Texto da descrição ausente ou inválido.",
        },
        status.HTTP_502_BAD_GATEWAY: {
            "model": ProblemaResponse,
            "description": "O provedor de avaliação está indisponível.",
        },
    },
)
def avaliar_descricao_vaga(
    body: AvaliarDescricaoVagaRequest,
    service: ServiceAvaliarDescricaoVagaDep,
) -> AvaliacaoDescricaoVagaResponse:
    """Retorna score e categorias estruturadas para uma descrição de vaga."""
    avaliacao = service.executar(body.to_dto())
    return AvaliacaoDescricaoVagaResponse.from_domain(avaliacao)


@router.get(
    "/vagas",
    response_model=VagasListagemResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar vagas",
    description="Lista as vagas capturadas de um perfil ainda não convertidas.",
)
def listar_vagas(
    perfil_identificador: str,
    service: ServiceListarVagasCapturadasDep,
) -> VagasListagemResponse:
    """Retorna as vagas capturadas do perfil informado."""
    vagas = service.executar(perfil_identificador)
    return VagasListagemResponse.from_dto(vagas)


@router.post(
    "/vagas",
    response_model=VagaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Capturar vaga",
    description="Registra uma nova vaga capturada para um perfil.",
)
def capturar_vaga(
    body: VagaCapturarRequest,
    service: ServiceCapturarVagaDep,
    response: Response,
    request: Request,
) -> VagaResponse:
    """Captura uma nova vaga a partir da descrição fornecida."""
    vaga = service.executar(body.to_dto())
    response.headers["Location"] = f"{request.url.path}/{vaga.id}"
    return VagaResponse.from_dto(vaga)


@router.post(
    "/vagas/extracoes",
    response_model=DadosVagaResponse,
    status_code=status.HTTP_200_OK,
    summary="Extrair dados de vaga",
    description=(
        "Lê cargo, empresa, local e descrição de uma vaga a partir do link ou do texto e devolve "
        "um rascunho para revisão. Nada é salvo. Quando link e texto são informados juntos, o texto "
        "tem prioridade. Se o link não puder ser lido, a resposta orienta a colar o texto da vaga."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Link inválido, fonte não suportada ou nenhum dado informado.",
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {
            "model": ProblemaResponse,
            "description": "Limite de leituras atingido; veja o cabeçalho `Retry-After`.",
        },
        status.HTTP_502_BAD_GATEWAY: {
            "model": ProblemaResponse,
            "description": "O site da vaga bloqueou a leitura, a vaga não existe ou não foi possível acessá-la.",
        },
    },
)
def extrair_dados_vaga(
    body: ExtracaoVagaRequest,
    service: ServiceExtrairDadosVagaDep,
    usuario: UsuarioAutenticadoDep,
) -> DadosVagaResponse:
    """Devolve o rascunho dos dados da vaga lida do link ou do texto."""
    dados = service.executar(body.to_dto(usuario_id=usuario.perfil_identificador))
    return DadosVagaResponse.from_domain(dados)


@router.post(
    "/vagas/deteccoes-de-idioma",
    response_model=IdiomaDetectadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Detectar o idioma de uma vaga",
    description=(
        "Sugere o idioma do currículo (português ou inglês) a partir do início da descrição. "
        "Se a detecção não for possível, devolve português com `detectado` falso. "
        "A operação não persiste o texto."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Texto da descrição ausente ou inválido.",
        },
    },
)
def detectar_idioma_da_vaga(
    body: DetectarIdiomaRequest,
    service: ServiceDetectarIdiomaDaVagaDep,
) -> IdiomaDetectadoResponse:
    """Devolve o idioma sugerido para o currículo, ou o padrão se não foi possível detectar."""
    return IdiomaDetectadoResponse.from_domain(service.executar(body.to_dto()))


@router.post(
    "/vagas/pre-analises",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Pré-analisar uma vaga",
    description=(
        "Pede a análise da descrição em segundo plano e responde na hora, sem corpo. Quando a adaptação "
        "ou o ATS pedirem a mesma descrição, a análise já estará pronta (ou em andamento). Falhas da "
        "análise não são informadas a quem pediu."
    ),
    responses={
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "model": ProblemaResponse,
            "description": "Texto da descrição ausente ou inválido.",
        },
        status.HTTP_429_TOO_MANY_REQUESTS: {
            "model": ProblemaResponse,
            "description": "Limite de pré-análises atingido; veja o cabeçalho `Retry-After`.",
        },
    },
)
def pre_analisar_vaga(
    body: PreAnalisarVagaRequest,
    service: ServicePreAnalisarVagaDep,
    limitador: LimitadorPreAnaliseVagaDep,
    usuario: UsuarioAutenticadoDep,
    segundo_plano: BackgroundTasks,
) -> Response:
    """Registra o uso da pessoa e deixa a análise para depois da resposta."""
    limitador.registrar(usuario.perfil_identificador)
    segundo_plano.add_task(service.executar, body.to_dto(usuario.perfil_identificador))
    return Response(status_code=status.HTTP_202_ACCEPTED)


_RESPOSTAS_DA_ANALISE = {
    status.HTTP_404_NOT_FOUND: {
        "model": ProblemaResponse,
        "description": "A vaga não existe ou pertence a outro perfil.",
    },
}


@router.post(
    "/vagas/{vaga_id}/analises",
    response_model=AnaliseDaVagaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analisar uma vaga capturada",
    description=(
        "Analisa a descrição da vaga e guarda a análise junto dela. Analisar de novo substitui "
        "a análise anterior."
    ),
    responses={
        **_RESPOSTAS_DA_ANALISE,
        status.HTTP_502_BAD_GATEWAY: {
            "model": ProblemaResponse,
            "description": "O analisador de vagas está indisponível.",
        },
    },
)
def analisar_vaga_capturada(
    vaga_id: str,
    perfil_identificador: str,
    service: ServiceAnalisarVagaCapturadaDep,
) -> AnaliseDaVagaResponse:
    """Devolve a análise recém-guardada da vaga."""
    vaga = service.executar(
        AnalisarVagaCapturadaInputDto(vaga_id=vaga_id, perfil_identificador=perfil_identificador)
    )
    return AnaliseDaVagaResponse.from_domain(vaga)


@router.get(
    "/vagas/{vaga_id}/analises",
    response_model=AnaliseDaVagaResponse,
    status_code=status.HTTP_200_OK,
    summary="Obter a análise de uma vaga",
    description="Devolve a análise guardada junto da vaga. Responde 404 se a vaga ainda não foi analisada.",
    responses=_RESPOSTAS_DA_ANALISE,
)
def obter_analise_da_vaga(
    vaga_id: str,
    perfil_identificador: str,
    service: ServiceObterAnaliseDaVagaDep,
) -> AnaliseDaVagaResponse:
    """Devolve a análise guardada, sem chamar o analisador."""
    vaga = service.executar(
        ObterAnaliseDaVagaInputDto(vaga_id=vaga_id, perfil_identificador=perfil_identificador)
    )
    return AnaliseDaVagaResponse.from_domain(vaga)


@router.delete(
    "/vagas/{vaga_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir uma vaga capturada",
    description=(
        "Exclui a vaga, a descrição e a análise guardada. A candidatura criada a partir da vaga "
        "permanece."
    ),
    responses=_RESPOSTAS_DA_ANALISE,
)
def excluir_vaga_capturada(
    vaga_id: str,
    perfil_identificador: str,
    service: ServiceExcluirVagaCapturadaDep,
) -> Response:
    """Exclusão manual feita pelo usuário; não há exclusão automática."""
    service.executar(
        ExcluirVagaCapturadaInputDto(vaga_id=vaga_id, perfil_identificador=perfil_identificador)
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
