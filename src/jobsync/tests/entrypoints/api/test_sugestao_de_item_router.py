"""Teste da rota que melhora uma responsabilidade ou conquista a partir do rascunho."""
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.curriculo.domain.refino import FocoRefino, SugestaoRefinada
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel
from jobsync.entrypoints.api.dependencies import obter_service_sugerir_texto_de_item
from jobsync.entrypoints.api.main import app

ROTA = "/v1/curriculos/itens/sugestoes"


class ServicoFake:
    def __init__(self, erro: Exception | None = None):
        self.entradas, self._erro = [], erro

    def executar(self, entrada):
        self.entradas.append(entrada)
        if self._erro:
            raise self._erro
        return SugestaoRefinada("Revisei o código da equipe.", FocoRefino.ADERENCIA_VAGA)


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    app.dependency_overrides.pop(obter_service_sugerir_texto_de_item, None)


def _corpo(**extras) -> dict:
    return {
        "descricao_vaga": "Vaga com code review.",
        "cargo_alvo": "Engenheiro Backend",
        "idioma_alvo": "pt",
        "nome_completo": "Ana Souza",
        "destino": "RESPONSABILIDADE",
        "texto": "Code reviews.",
        "requisito": "code reviews",
        "experiencia": {"cargo": "Dev", "empresa": "Acme", "skills": ["Java"]},
        **extras,
    }


def _servico(erro: Exception | None = None) -> ServicoFake:
    servico = ServicoFake(erro)
    app.dependency_overrides[obter_service_sugerir_texto_de_item] = lambda: servico
    return servico


def test_devolve_o_texto_sugerido_e_o_foco(client: TestClient):
    servico = _servico()

    resposta = client.post(ROTA, json=_corpo(refino={"tentativa": 2, "sugestoes_anteriores": ["Antes."]}))

    assert resposta.status_code == 200
    assert resposta.json() == {"texto_sugerido": "Revisei o código da equipe.", "foco": "aderencia_vaga"}
    entrada = servico.entradas[0]
    assert entrada.texto == "Code reviews."
    assert entrada.destino.name == "RESPONSABILIDADE"
    assert entrada.requisito == "code reviews"
    assert entrada.experiencia.skills == ("Java",)
    assert entrada.contexto.cargo_alvo == "Engenheiro Backend"
    assert entrada.refino.tentativa == 2


def test_experiencia_e_opcional(client: TestClient):
    servico = _servico()
    corpo = _corpo()
    del corpo["experiencia"]

    resposta = client.post(ROTA, json=corpo)

    assert resposta.status_code == 200
    assert servico.entradas[0].experiencia is None


def test_entrada_invalida_devolve_422(client: TestClient):
    _servico(ValueError("Escreva o texto antes de pedir a sugestão."))

    resposta = client.post(ROTA, json=_corpo())

    assert resposta.status_code == 422
    assert "Escreva o texto" in resposta.json()["detail"]


def test_destino_desconhecido_devolve_422(client: TestClient):
    servico = _servico()

    resposta = client.post(ROTA, json=_corpo(destino="OUTRO"))

    assert resposta.status_code == 422
    assert servico.entradas == []


def test_ia_indisponivel_devolve_502(client: TestClient):
    _servico(SugestaoIAIndisponivel())

    resposta = client.post(ROTA, json=_corpo())

    assert resposta.status_code == 502
