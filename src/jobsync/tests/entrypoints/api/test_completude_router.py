from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.curriculo.domain.completude_do_perfil import PerguntaDeCompletude, TipoDePerguntaDeCompletude
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import PerfilDeOrigemNaoEncontrado
from jobsync.entrypoints.api.dependencies import obter_service_gerar_perguntas_de_completude
from jobsync.entrypoints.api.main import app
from jobsync.entrypoints.dependencies import obter_repositorio_perfil_estruturado
from jobsync.perfil_estruturado.adapters.perfil_estruturado_repository_fake import (
    PerfilEstruturadoRepositoryFake,
)
from jobsync.perfil_estruturado.domain.perfil_estruturado import ExperienciaProfissional, PerfilEstruturado

URL_PERGUNTAS = "/v1/curriculos/perguntas-de-completude"
URL_GRAVACAO = "/v1/perfil-estruturado/adriano/completudes"


class ServicoFake:
    def __init__(self, perguntas=(), erro: Exception | None = None) -> None:
        self.perguntas = perguntas
        self.erro = erro
        self.entradas = []

    def executar(self, input_dto):
        self.entradas.append(input_dto)
        if self.erro is not None:
            raise self.erro
        return self.perguntas


def _corpo_das_perguntas() -> dict:
    return {
        "perfil_identificador": "adriano",
        "analise_vaga": {
            "requisitos": [
                {
                    "nome": "Java",
                    "categoria": "TECNOLOGIA",
                    "tipo": "EXPLICITO",
                    "importancia": "OBRIGATORIO",
                    "importancia_incerta": False,
                }
            ],
            "texto_original": "Vaga com Java.",
        },
    }


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    app.dependency_overrides.pop(obter_service_gerar_perguntas_de_completude, None)


class TestPerguntasDeCompletudeRouter:
    def test_devolve_as_perguntas_com_tipo_indice_e_tecnologia(self, client: TestClient):
        perguntas = (
            PerguntaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, "Quais produtos?", 0),
            PerguntaDeCompletude(TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA, "Qual versão?", 1, "Java"),
        )
        app.dependency_overrides[obter_service_gerar_perguntas_de_completude] = lambda: ServicoFake(perguntas)

        resposta = client.post(URL_PERGUNTAS, json=_corpo_das_perguntas())

        assert resposta.status_code == 200
        assert resposta.json()["perguntas"] == [
            {"tipo": "PRODUTOS", "texto": "Quais produtos?", "experiencia_indice": 0, "tecnologia": None},
            {"tipo": "VERSAO_DA_TECNOLOGIA", "texto": "Qual versão?", "experiencia_indice": 1, "tecnologia": "Java"},
        ]

    def test_perfil_inexistente_devolve_404(self, client: TestClient):
        servico = ServicoFake(erro=PerfilDeOrigemNaoEncontrado())
        app.dependency_overrides[obter_service_gerar_perguntas_de_completude] = lambda: servico

        resposta = client.post(URL_PERGUNTAS, json=_corpo_das_perguntas())

        assert resposta.status_code == 404

    @pytest.mark.parametrize("campo", ["perfil_identificador", "analise_vaga"])
    def test_campo_obrigatorio_ausente_devolve_422(self, client: TestClient, campo):
        servico = ServicoFake()
        app.dependency_overrides[obter_service_gerar_perguntas_de_completude] = lambda: servico
        corpo = _corpo_das_perguntas()
        del corpo[campo]

        resposta = client.post(URL_PERGUNTAS, json=corpo)

        assert resposta.status_code == 422
        assert servico.entradas == []


def _perfil(**overrides) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="adriano",
        nome_completo="Adriano Teixeira",
        email="adriano@email.com",
        linkedin="",
        resumo_profissional="Backend.",
        experiencias=(ExperienciaProfissional("Neoway", "Dev Java", "2020", "APIs."),),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=("Java",),
        gravar_elucidacoes_no_perfil=True,
    )
    dados.update(overrides)
    return PerfilEstruturado(**dados)


@pytest.fixture
def repositorio() -> PerfilEstruturadoRepositoryFake:
    repositorio = PerfilEstruturadoRepositoryFake()
    repositorio.salvar(_perfil())
    return repositorio


@pytest.fixture
def client_do_perfil(repositorio) -> Generator[TestClient, None, None]:
    app.dependency_overrides[obter_repositorio_perfil_estruturado] = lambda: repositorio
    yield TestClient(app)
    app.dependency_overrides.pop(obter_repositorio_perfil_estruturado, None)


CORPO_DA_GRAVACAO = {
    "confirmado": True,
    "respostas": [{"tipo": "PRODUTOS", "experiencia_indice": 0, "resposta": "Portal, App Beta"}],
}


class TestGravarCompletudeRouter:
    def test_confirmada_grava_e_devolve_o_perfil_atualizado(self, client_do_perfil: TestClient):
        resposta = client_do_perfil.post(URL_GRAVACAO, json=CORPO_DA_GRAVACAO)

        assert resposta.status_code == 200
        assert resposta.json()["experiencias"][0]["produtos"] == ["Portal", "App Beta"]

    def test_sem_confirmacao_devolve_422_e_nao_grava(self, client_do_perfil: TestClient, repositorio):
        resposta = client_do_perfil.post(URL_GRAVACAO, json={**CORPO_DA_GRAVACAO, "confirmado": False})

        assert resposta.status_code == 422
        assert repositorio.buscar_por_perfil("adriano").experiencias[0].produtos == ()

    def test_experiencia_inexistente_devolve_404(self, client_do_perfil: TestClient):
        corpo = {**CORPO_DA_GRAVACAO, "respostas": [{**CORPO_DA_GRAVACAO["respostas"][0], "experiencia_indice": 9}]}

        resposta = client_do_perfil.post(URL_GRAVACAO, json=corpo)

        assert resposta.status_code == 404

    def test_perfil_inexistente_devolve_404(self, client_do_perfil: TestClient):
        resposta = client_do_perfil.post("/v1/perfil-estruturado/outro/completudes", json=CORPO_DA_GRAVACAO)

        assert resposta.status_code == 404
