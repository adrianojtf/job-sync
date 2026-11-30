from collections.abc import Generator
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from jobsync.entrypoints.api.dependencies import (
    obter_service_analisar_vaga_capturada,
    obter_service_excluir_vaga_capturada,
    obter_service_obter_analise_da_vaga,
)
from jobsync.entrypoints.api.main import app
from jobsync.vaga import AnaliseVaga, Vaga
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)
from jobsync.vaga.domain.exceptions import AnaliseDaVagaNaoEncontrada, VagaNaoEncontrada
from jobsync.vaga.service_layer.analisar_vaga_capturada import AnaliseDaVagaIndisponivel

MOMENTO = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _vaga_analisada() -> Vaga:
    requisito = RequisitoTecnico(
        "java",
        CategoriaRequisitoTecnico.TECNOLOGIA,
        TipoRequisitoTecnico.EXPLICITO,
        OrigemRequisitoTecnico.DESCRICAO_VAGA,
        importancia=ImportanciaRequisito.OBRIGATORIO,
        importancia_incerta=False,
    )
    return Vaga(
        id="v1",
        perfil_identificador="matheus",
        texto_descricao="Vaga de Java.",
        data_captura=MOMENTO,
        analise_vaga=AnaliseVaga((requisito,), (), "Vaga de Java."),
        analisada_em=MOMENTO,
    )


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    for dependencia in (
        obter_service_analisar_vaga_capturada,
        obter_service_obter_analise_da_vaga,
        obter_service_excluir_vaga_capturada,
    ):
        app.dependency_overrides.pop(dependencia, None)


class TestAnaliseDaVagaRouter:
    def test_post_analisa_a_vaga_e_devolve_a_analise_guardada(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                assert (input_dto.vaga_id, input_dto.perfil_identificador) == ("v1", "matheus")
                return _vaga_analisada()

        app.dependency_overrides[obter_service_analisar_vaga_capturada] = ServiceFake

        response = client.post("/v1/vagas/v1/analises?perfil_identificador=matheus")

        assert response.status_code == 201
        dados = response.json()
        assert dados["analisada_em"] == "2026-11-30T12:00:00Z"
        requisito = dados["analise"]["requisitos"][0]
        assert requisito["nome"] == "java"
        assert requisito["importancia"] == "OBRIGATORIO"
        assert requisito["importancia_incerta"] is False

    def test_post_de_vaga_inexistente_devolve_404(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                raise VagaNaoEncontrada()

        app.dependency_overrides[obter_service_analisar_vaga_capturada] = ServiceFake

        response = client.post("/v1/vagas/v9/analises?perfil_identificador=matheus")

        assert response.status_code == 404
        assert response.json()["title"] == "Vaga não encontrada"

    def test_post_com_o_analisador_indisponivel_devolve_502(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                raise AnaliseDaVagaIndisponivel()

        app.dependency_overrides[obter_service_analisar_vaga_capturada] = ServiceFake

        response = client.post("/v1/vagas/v1/analises?perfil_identificador=matheus")

        assert response.status_code == 502
        assert response.json()["title"] == "Análise de vaga indisponível"

    def test_post_sem_o_perfil_devolve_422(self, client: TestClient):
        app.dependency_overrides[obter_service_analisar_vaga_capturada] = lambda: None

        response = client.post("/v1/vagas/v1/analises")

        assert response.status_code == 422

    def test_get_devolve_a_analise_guardada(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                return _vaga_analisada()

        app.dependency_overrides[obter_service_obter_analise_da_vaga] = ServiceFake

        response = client.get("/v1/vagas/v1/analises?perfil_identificador=matheus")

        assert response.status_code == 200
        assert response.json()["analise"]["texto_original"] == "Vaga de Java."

    def test_get_de_vaga_ainda_nao_analisada_devolve_404(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                raise AnaliseDaVagaNaoEncontrada()

        app.dependency_overrides[obter_service_obter_analise_da_vaga] = ServiceFake

        response = client.get("/v1/vagas/v1/analises?perfil_identificador=matheus")

        assert response.status_code == 404
        assert response.json()["title"] == "Análise não encontrada"

    def test_delete_exclui_a_vaga_e_devolve_204(self, client: TestClient):
        chamadas = []

        class ServiceFake:
            def executar(self, input_dto):
                chamadas.append((input_dto.vaga_id, input_dto.perfil_identificador))

        app.dependency_overrides[obter_service_excluir_vaga_capturada] = ServiceFake

        response = client.delete("/v1/vagas/v1?perfil_identificador=matheus")

        assert response.status_code == 204
        assert response.content == b""
        assert chamadas == [("v1", "matheus")]

    def test_delete_de_vaga_inexistente_devolve_404(self, client: TestClient):
        class ServiceFake:
            def executar(self, input_dto):
                raise VagaNaoEncontrada()

        app.dependency_overrides[obter_service_excluir_vaga_capturada] = ServiceFake

        response = client.delete("/v1/vagas/v9?perfil_identificador=matheus")

        assert response.status_code == 404
