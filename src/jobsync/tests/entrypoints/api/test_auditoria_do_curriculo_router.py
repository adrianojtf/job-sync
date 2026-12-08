from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.curriculo.domain.pendencia_do_curriculo import (
    CodigoDePendencia,
    PendenciaDoCurriculo,
    SeveridadeDaPendencia,
)
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import PerfilDeOrigemNaoEncontrado
from jobsync.entrypoints.api.dependencies import obter_service_auditar_curriculo
from jobsync.entrypoints.api.main import app

URL = "/v1/curriculos/auditar"


def _pendencias():
    return (
        PendenciaDoCurriculo(
            CodigoDePendencia.OBRIGATORIO_SEM_EVIDENCIA,
            SeveridadeDaPendencia.CRITICA,
            "Vaga",
            "A vaga exige Kafka e o seu perfil não traz evidência.",
            "Inclua a experiência no perfil.",
        ),
        PendenciaDoCurriculo(
            CodigoDePendencia.METRICA_FRACA,
            SeveridadeDaPendencia.ATENCAO,
            "Experiências",
            "Em Dev (Acme), 1 conquista(s) sem número ou resultado.",
            "Acrescente o resultado só se você o conhece.",
        ),
    )


def _corpo(**ajustes) -> dict:
    corpo = {
        "perfil_identificador": "perfil-1",
        "idioma_alvo": "pt",
        "curriculo_em_edicao": {
            "nome_completo": "Ana Souza",
            "email": "ana@ex.com",
            "linkedin": "",
            "secoes": [{"tipo": "PERFIL", "titulo": "Perfil", "conteudo": "Engenheira backend."}],
            "experiencias": [
                {
                    "cargo": "Dev",
                    "empresa": "Acme",
                    "periodo": "2020 - 2022",
                    "conquistas": ["Participei do desenvolvimento."],
                    "contexto": "",
                }
            ],
        },
        "analise_vaga": {
            "requisitos": [
                {
                    "nome": "Kafka",
                    "categoria": "TECNOLOGIA",
                    "tipo": "EXPLICITO",
                    "importancia": "OBRIGATORIO",
                    "importancia_incerta": False,
                }
            ],
            "texto_original": "Vaga de backend com Kafka.",
        },
    }
    return {**corpo, **ajustes}


class ServicoFake:
    def __init__(self, pendencias=(), erro: Exception | None = None) -> None:
        self.pendencias = pendencias
        self.erro = erro
        self.entradas = []

    def executar(self, input_dto):
        self.entradas.append(input_dto)
        if self.erro is not None:
            raise self.erro
        return self.pendencias


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    app.dependency_overrides.pop(obter_service_auditar_curriculo, None)


def _usar(servico: ServicoFake) -> ServicoFake:
    app.dependency_overrides[obter_service_auditar_curriculo] = lambda: servico
    return servico


class TestAuditoriaDoCurriculoRouter:
    def test_devolve_as_pendencias_com_as_contagens_por_severidade(self, client: TestClient):
        _usar(ServicoFake(_pendencias()))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 200
        dados = response.json()
        assert dados["criticas"] == 1
        assert dados["atencao"] == 1
        assert dados["pendencias"][0] == {
            "codigo": "OBRIGATORIO_SEM_EVIDENCIA",
            "severidade": "CRITICA",
            "secao": "Vaga",
            "mensagem": "A vaga exige Kafka e o seu perfil não traz evidência.",
            "acao": "Inclua a experiência no perfil.",
        }

    def test_sem_pendencias_devolve_lista_vazia(self, client: TestClient):
        _usar(ServicoFake(()))

        dados = client.post(URL, json=_corpo()).json()

        assert dados == {"pendencias": [], "criticas": 0, "atencao": 0}

    def test_repassa_perfil_rascunho_editado_e_analise_da_vaga_ao_servico(self, client: TestClient):
        servico = _usar(ServicoFake(()))

        client.post(URL, json=_corpo())

        entrada = servico.entradas[0]
        assert entrada.perfil_identificador == "perfil-1"
        assert entrada.rascunho.experiencias[0].conquistas == ("Participei do desenvolvimento.",)
        assert entrada.analise_vaga.requisitos[0].nome == "Kafka"

    @pytest.mark.parametrize("campo", ["perfil_identificador", "curriculo_em_edicao", "analise_vaga"])
    def test_campo_obrigatorio_ausente_devolve_422(self, client: TestClient, campo):
        servico = _usar(ServicoFake(()))
        corpo = _corpo()
        del corpo[campo]

        response = client.post(URL, json=corpo)

        assert response.status_code == 422
        assert servico.entradas == []

    def test_rascunho_invalido_devolve_422(self, client: TestClient):
        servico = _usar(ServicoFake(()))
        corpo = _corpo()
        corpo["curriculo_em_edicao"]["nome_completo"] = "  "

        response = client.post(URL, json=corpo)

        assert response.status_code == 422
        assert servico.entradas == []

    def test_recusa_do_servico_vira_422_com_a_mensagem(self, client: TestClient):
        _usar(ServicoFake(erro=ValueError("A auditoria exige um rascunho com experiências estruturadas.")))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 422
        assert "experiências estruturadas" in response.json()["detail"]

    def test_perfil_inexistente_devolve_404(self, client: TestClient):
        _usar(ServicoFake(erro=PerfilDeOrigemNaoEncontrado()))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 404

    def test_perfil_de_outra_pessoa_devolve_403(self, client: TestClient, como_perfil):
        servico = _usar(ServicoFake(()))
        como_perfil("meu-perfil")

        response = client.post(URL, json=_corpo(perfil_identificador="perfil-de-outra-pessoa"))

        assert response.status_code == 403
        assert servico.entradas == []

    def test_openapi_documenta_a_rota(self, client: TestClient):
        operacao = client.get("/openapi.json").json()["paths"][URL]["post"]

        assert operacao["summary"]
        for codigo in ("200", "404", "422"):
            assert codigo in operacao["responses"]
