from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.entrypoints.api.main import app
from jobsync.entrypoints.dependencies import obter_repositorio_perfil_estruturado
from jobsync.perfil_estruturado.adapters.perfil_estruturado_repository_fake import (
    PerfilEstruturadoRepositoryFake,
)
from jobsync.perfil_estruturado.domain.perfil_estruturado import ExperienciaProfissional, PerfilEstruturado


def _perfil(**overrides) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="adriano",
        nome_completo="Adriano Teixeira",
        email="adriano@email.com",
        linkedin="",
        resumo_profissional="Backend.",
        experiencias=(
            ExperienciaProfissional("Neoway", "Dev Java", "2020", "APIs."),
            ExperienciaProfissional("TechCorp", "Engenheiro", "2022", "Backend."),
        ),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=("Java",),
    )
    dados.update(overrides)
    return PerfilEstruturado(**dados)


@pytest.fixture
def repositorio() -> PerfilEstruturadoRepositoryFake:
    repositorio = PerfilEstruturadoRepositoryFake()
    repositorio.salvar(_perfil())
    return repositorio


@pytest.fixture
def client(repositorio) -> Generator[TestClient, None, None]:
    app.dependency_overrides[obter_repositorio_perfil_estruturado] = lambda: repositorio

    yield TestClient(app)

    app.dependency_overrides.pop(obter_repositorio_perfil_estruturado, None)


URL = "/v1/perfil-estruturado/adriano/experiencias/1/elucidacoes"
CORPO = {
    "itens": [
        {"destino": "RESPONSABILIDADE", "texto": "Usei Kafka em eventos."},
        {"destino": "SKILL", "texto": "Kafka"},
        {"destino": "CONQUISTA", "texto": "Reduzi a latência em 30%."},
    ]
}


class TestAplicarElucidacaoRouter:
    def test_grava_os_itens_e_devolve_o_perfil_atualizado(self, client: TestClient):
        resposta = client.post(URL, json=CORPO)

        assert resposta.status_code == 200
        experiencia = resposta.json()["experiencias"][1]
        assert experiencia["responsabilidades"] == ["Usei Kafka em eventos."]
        assert experiencia["skills"] == [{"nome": "Kafka", "origem": "ADICIONADA_ATS"}]
        assert experiencia["conquistas"] == [{"texto": "Reduzi a latência em 30%.", "origem": "ELUCIDACAO_ATS"}]

    def test_item_com_substitui_edita_a_responsabilidade_existente(self, client: TestClient, repositorio):
        repositorio.salvar(
            _perfil(
                experiencias=(
                    ExperienciaProfissional("Neoway", "Dev Java", "2020", "APIs."),
                    ExperienciaProfissional(
                        "TechCorp", "Engenheiro", "2022", "", responsabilidades=("Manter APIs.",)
                    ),
                )
            )
        )
        corpo = {
            "itens": [
                {"destino": "RESPONSABILIDADE", "texto": "Mantive APIs com Kafka.", "substitui": "Manter APIs."}
            ]
        }

        resposta = client.post(URL, json=corpo)

        assert resposta.status_code == 200
        assert resposta.json()["experiencias"][1]["responsabilidades"] == ["Mantive APIs com Kafka."]

    def test_os_itens_ficam_gravados_no_perfil(self, client: TestClient, repositorio):
        client.post(URL, json=CORPO)

        assert repositorio.buscar_por_perfil("adriano").experiencias[1].nomes_das_skills == ("Kafka",)

    def test_com_a_gravacao_desligada_devolve_o_perfil_sem_mudanca_e_informa_a_configuracao(
        self, client: TestClient, repositorio
    ):
        repositorio.salvar(_perfil(gravar_elucidacoes_no_perfil=False))

        resposta = client.post(URL, json=CORPO)

        assert resposta.status_code == 200
        assert resposta.json()["gravar_elucidacoes_no_perfil"] is False
        assert resposta.json()["experiencias"][1]["skills"] == []

    def test_perfil_inexistente_devolve_404(self, client: TestClient):
        resposta = client.post("/v1/perfil-estruturado/outro/experiencias/0/elucidacoes", json=CORPO)

        assert resposta.status_code == 404

    def test_experiencia_inexistente_devolve_404(self, client: TestClient):
        resposta = client.post("/v1/perfil-estruturado/adriano/experiencias/9/elucidacoes", json=CORPO)

        assert resposta.status_code == 404

    @pytest.mark.parametrize(
        "corpo",
        [
            {"itens": []},
            {"itens": [{"destino": "INVENTADO", "texto": "x"}]},
            {"itens": [{"destino": "SKILL", "texto": "  "}]},
            {},
        ],
    )
    def test_corpo_invalido_devolve_422(self, client: TestClient, corpo):
        assert client.post(URL, json=corpo).status_code == 422
