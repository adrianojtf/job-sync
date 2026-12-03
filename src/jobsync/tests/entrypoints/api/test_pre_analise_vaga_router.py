import logging
from collections.abc import Generator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from jobsync.entrypoints.api.dependencies import (
    obter_limitador_pre_analise_vaga,
    obter_service_pre_analisar_vaga,
)
from jobsync.entrypoints.api.main import app
from jobsync.entrypoints.autenticacao_config import obter_configuracao_http
from jobsync.vaga import LimiteLeituraVagaExcedido
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort
from jobsync.vaga.service_layer.pre_analisar_vaga import PreAnalisarVaga

URL = "/v1/vagas/pre-analises"
DESCRICAO = "Engenheiro de Software Python com FastAPI."


class ServiceFake:
    def __init__(self):
        self.entradas: list = []

    def executar(self, input_dto) -> None:
        self.entradas.append(input_dto)


class LimitadorFake:
    def __init__(self, erro: Exception | None = None):
        self.erro = erro
        self.usuarios: list[str] = []

    def registrar(self, usuario_id: str) -> None:
        self.usuarios.append(usuario_id)
        if self.erro is not None:
            raise self.erro


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    app.dependency_overrides.pop(obter_service_pre_analisar_vaga, None)
    app.dependency_overrides.pop(obter_limitador_pre_analise_vaga, None)


def _usar(service, limitador: LimitadorFake | None = None) -> LimitadorFake:
    limitador = limitador or LimitadorFake()
    app.dependency_overrides[obter_service_pre_analisar_vaga] = lambda: service
    app.dependency_overrides[obter_limitador_pre_analise_vaga] = lambda: limitador
    return limitador


class TestPreAnaliseVagaRouter:
    def test_aceita_o_pedido_e_responde_202_sem_corpo(self, client: TestClient, como_perfil):
        como_perfil("perfil-1")
        service = ServiceFake()
        _usar(service)

        response = client.post(URL, json={"descricao_vaga": DESCRICAO})

        assert response.status_code == 202
        assert response.content == b""

    def test_entrega_a_descricao_e_o_perfil_da_sessao_ao_caso_de_uso(self, client: TestClient, como_perfil):
        como_perfil("perfil-1")
        service = ServiceFake()
        _usar(service)

        client.post(URL, json={"descricao_vaga": DESCRICAO})

        (entrada,) = service.entradas
        assert entrada.descricao_vaga == DESCRICAO
        assert entrada.perfil_identificador == "perfil-1"

    def test_a_analise_roda_depois_da_resposta_em_segundo_plano(self, client: TestClient):
        ordem: list[str] = []

        class ServiceQueRegistra:
            def executar(self, input_dto) -> None:
                ordem.append("analise")

        _usar(ServiceQueRegistra())

        client.post(URL, json={"descricao_vaga": DESCRICAO})

        assert ordem == ["analise"]

    @pytest.mark.parametrize("corpo", [{}, {"descricao_vaga": ""}, {"descricao_vaga": "   "}, {"descricao_vaga": 3}])
    def test_descricao_ausente_ou_vazia_devolve_422_sem_gastar_o_limite(self, client: TestClient, corpo):
        service = ServiceFake()
        limitador = _usar(service)

        response = client.post(URL, json=corpo)

        assert response.status_code == 422
        assert service.entradas == []
        assert limitador.usuarios == []

    def test_consome_o_limite_da_pessoa_da_sessao(self, client: TestClient, como_perfil):
        como_perfil("perfil-7")
        limitador = _usar(ServiceFake())

        client.post(URL, json={"descricao_vaga": DESCRICAO})

        assert limitador.usuarios == ["perfil-7"]

    def test_limite_excedido_devolve_429_com_retry_after_e_nao_analisa(self, client: TestClient):
        service = ServiceFake()
        _usar(service, LimitadorFake(LimiteLeituraVagaExcedido(segundos_para_nova_tentativa=42)))

        response = client.post(URL, json={"descricao_vaga": DESCRICAO})

        assert response.status_code == 429
        assert response.headers["Retry-After"] == "42"
        assert response.json()["type"].endswith("/limite-leitura-vaga")
        assert service.entradas == []

    def test_falha_da_analise_em_segundo_plano_nao_aparece_para_quem_pediu(self, client: TestClient, caplog):
        analisador = MagicMock(spec=JobDescriptionAnalyzerPort)
        analisador.analisar.side_effect = RuntimeError("OpenAI fora do ar")
        _usar(PreAnalisarVaga(analisador))

        with caplog.at_level(logging.WARNING):
            response = client.post(URL, json={"descricao_vaga": DESCRICAO})

        assert response.status_code == 202
        analisador.analisar.assert_called_once_with(DESCRICAO)
        assert "OpenAI fora do ar" not in caplog.text

    @pytest.mark.sem_sessao_simulada
    def test_exige_sessao(self, client: TestClient):
        service = ServiceFake()
        limitador = _usar(service)

        response = client.post(URL, json={"descricao_vaga": DESCRICAO})

        assert response.status_code == 401
        assert service.entradas == []
        assert limitador.usuarios == []

    def test_recusa_origem_desconhecida_com_cookie_de_sessao(self, client: TestClient):
        service = ServiceFake()
        _usar(service)
        client.cookies.set(obter_configuracao_http().nome_cookie_sessao, "sessao")

        response = client.post(
            URL, json={"descricao_vaga": DESCRICAO}, headers={"Origin": "https://evil.example.com"}
        )

        assert response.status_code == 403
        assert service.entradas == []

    def test_a_rota_aparece_na_documentacao_openapi(self, client: TestClient):
        esquema = client.get("/openapi.json").json()

        operacao = esquema["paths"][URL]["post"]
        assert set(operacao["responses"]) >= {"202", "422", "429"}
