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
            ExperienciaProfissional("Neoway", "Dev Java", "2020", "", responsabilidades=("Manter APIs.",)),
            ExperienciaProfissional("TechCorp", "Engenheiro", "2022", "", responsabilidades=("Revisar código.",)),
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


URL = "/v1/perfil-estruturado/adriano/experiencias/0/adicoes-de-skill"
CORPO = {"skill": "Redis", "substituicoes": [{"original": "Manter APIs.", "nova": "Manter APIs com Redis."}]}


class TestAdicaoDeSkillRouter:
    def test_grava_a_skill_e_a_substituicao_e_devolve_o_perfil(self, client: TestClient):
        resposta = client.post(URL, json=CORPO)

        assert resposta.status_code == 200
        corpo = resposta.json()
        experiencia = corpo["perfil"]["experiencias"][0]
        assert experiencia["skills"] == [{"nome": "Redis", "origem": "ADICIONADA_ATS"}]
        assert experiencia["responsabilidades"] == ["Manter APIs com Redis."]
        assert corpo["perfil"]["tecnologias"] == ["Java", "Redis"]
        assert corpo["substituicoes_nao_encontradas"] == []

    def test_fica_gravado_no_perfil(self, client: TestClient, repositorio):
        client.post(URL, json=CORPO)

        assert repositorio.buscar_por_perfil("adriano").experiencias[0].nomes_das_skills == ("Redis",)

    def test_sem_substituicoes_grava_so_a_skill(self, client: TestClient):
        resposta = client.post(URL, json={"skill": "Redis"})

        assert resposta.status_code == 200
        assert resposta.json()["perfil"]["experiencias"][0]["skills"] == [{"nome": "Redis", "origem": "ADICIONADA_ATS"}]

    def test_original_que_mudou_informa_e_grava_so_a_skill(self, client: TestClient):
        corpo = {"skill": "Redis", "substituicoes": [{"original": "Texto que mudou.", "nova": "Texto que mudou com Redis."}]}

        resposta = client.post(URL, json=corpo)

        assert resposta.json()["substituicoes_nao_encontradas"] == ["Texto que mudou."]
        assert resposta.json()["perfil"]["experiencias"][0]["skills"] == [{"nome": "Redis", "origem": "ADICIONADA_ATS"}]

    def test_com_a_gravacao_desligada_devolve_o_perfil_sem_mudanca(self, client: TestClient, repositorio):
        repositorio.salvar(_perfil(gravar_elucidacoes_no_perfil=False))

        resposta = client.post(URL, json=CORPO)

        assert resposta.status_code == 200
        assert resposta.json()["perfil"]["gravar_elucidacoes_no_perfil"] is False
        assert resposta.json()["perfil"]["experiencias"][0]["skills"] == []

    def test_perfil_inexistente_devolve_404(self, client: TestClient):
        assert client.post("/v1/perfil-estruturado/outro/experiencias/0/adicoes-de-skill", json=CORPO).status_code == 404

    def test_experiencia_inexistente_devolve_404(self, client: TestClient):
        assert client.post("/v1/perfil-estruturado/adriano/experiencias/9/adicoes-de-skill", json=CORPO).status_code == 404

    @pytest.mark.parametrize(
        "corpo",
        [
            {},
            {"skill": "  "},
            {"skill": "Redis", "substituicoes": [{"original": "Manter APIs.", "nova": "Manter APIs para 500 clientes com Redis."}]},
            {"skill": "Redis", "substituicoes": [{"original": "Manter APIs.", "nova": "Outra coisa com Redis."}]},
        ],
    )
    def test_corpo_invalido_ou_reescrita_que_nao_so_acrescenta_a_skill_devolve_422(self, client: TestClient, corpo):
        assert client.post(URL, json=corpo).status_code == 422
