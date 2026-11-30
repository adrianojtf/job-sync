import os
from collections.abc import Generator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from jobsync.entrypoints.api.dependencies import obter_service_detectar_idioma_da_vaga
from jobsync.entrypoints.api.main import app
from jobsync.vaga.domain.idioma_detectado import IdiomaDetectado


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    app.dependency_overrides.pop(obter_service_detectar_idioma_da_vaga, None)


class TestDeteccaoIdiomaVagaRouter:
    def test_post_devolve_o_idioma_detectado(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                assert input_dto.descricao_vaga == "Backend engineer wanted."
                return IdiomaDetectado("en", 0.93, True)

        app.dependency_overrides[obter_service_detectar_idioma_da_vaga] = ServiceFake

        response = client.post("/v1/vagas/deteccoes-de-idioma", json={"descricao_vaga": "Backend engineer wanted."})

        assert response.status_code == 200
        assert response.json() == {"idioma": "en", "confianca": 0.93, "detectado": True}

    def test_post_devolve_o_padrao_quando_nao_foi_possivel_detectar(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                return IdiomaDetectado.padrao()

        app.dependency_overrides[obter_service_detectar_idioma_da_vaga] = ServiceFake

        response = client.post("/v1/vagas/deteccoes-de-idioma", json={"descricao_vaga": "texto"})

        assert response.status_code == 200
        assert response.json() == {"idioma": "pt", "confianca": 0.0, "detectado": False}

    @pytest.mark.parametrize("descricao", ["", "   "])
    def test_post_rejeita_descricao_vazia(self, client: TestClient, descricao: str):
        app.dependency_overrides[obter_service_detectar_idioma_da_vaga] = lambda: None

        response = client.post("/v1/vagas/deteccoes-de-idioma", json={"descricao_vaga": descricao})

        assert response.status_code == 422
        assert response.json()["title"] == "Requisição inválida"

    def test_post_rejeita_corpo_sem_descricao(self, client: TestClient):
        app.dependency_overrides[obter_service_detectar_idioma_da_vaga] = lambda: None

        response = client.post("/v1/vagas/deteccoes-de-idioma", json={})

        assert response.status_code == 422

    def test_post_sem_a_chave_do_jev_devolve_o_idioma_padrao(self, client: TestClient):
        with patch.dict(os.environ):
            os.environ.pop("TYPESAFE_API_KEY", None)

            response = client.post("/v1/vagas/deteccoes-de-idioma", json={"descricao_vaga": "Backend engineer wanted."})

        assert response.status_code == 200
        assert response.json() == {"idioma": "pt", "confianca": 0.0, "detectado": False}
