"""Testes do endpoint de encaixe de skill (JOB-0050)."""
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.curriculo.domain.adicao_de_skill import PropostaDeEncaixe
from jobsync.curriculo.domain.encaixador_de_skill_port import EncaixadorDeSkillPort
from jobsync.curriculo.service_layer.propor_encaixe_de_skill import ProporEncaixeDeSkill
from jobsync.entrypoints.api.dependencies import obter_service_propor_encaixe_de_skill
from jobsync.entrypoints.api.main import app


class EncaixadorFake(EncaixadorDeSkillPort):
    def __init__(self, erro: Exception | None = None):
        self._erro = erro
        self.chamadas = []

    def propor(self, skill, experiencias, contexto):
        self.chamadas.append((skill, experiencias, contexto))
        if self._erro:
            raise self._erro
        return (PropostaDeEncaixe(0, 0, "x", "Mantive APIs de pagamento usando Redis."),)


CORPO = {
    "descricao_vaga": "Vaga de backend com Redis.",
    "cargo_alvo": "Engenheiro Backend",
    "idioma_alvo": "pt",
    "nome_completo": "Ana Souza",
    "email": "ana@ex.com",
    "skill": "Redis",
    "experiencias": [
        {"indice": 0, "cargo": "Dev", "empresa": "Acme", "responsabilidades": ["Mantive APIs de pagamento."]},
        {"indice": 1, "cargo": "QA", "empresa": "Beta", "responsabilidades": ["Automatizei testes."]},
    ],
}


@pytest.fixture
def encaixador() -> EncaixadorFake:
    return EncaixadorFake()


@pytest.fixture
def client(encaixador) -> Generator[TestClient, None, None]:
    app.dependency_overrides[obter_service_propor_encaixe_de_skill] = lambda: ProporEncaixeDeSkill(encaixador)

    yield TestClient(app)

    app.dependency_overrides.pop(obter_service_propor_encaixe_de_skill, None)


class TestPostEncaixesDeSkill:
    def test_devolve_as_propostas_com_o_original_do_dado(self, client: TestClient):
        resposta = client.post("/v1/curriculos/encaixes-de-skill", json=CORPO)

        assert resposta.status_code == 200
        assert resposta.json()["propostas"] == [
            {
                "indice_experiencia": 0,
                "indice_responsabilidade": 0,
                "original": "Mantive APIs de pagamento.",
                "reescrita": "Mantive APIs de pagamento usando Redis.",
            }
        ]

    def test_entrega_skill_experiencias_e_termos_pessoais_ao_servico(self, client: TestClient, encaixador):
        client.post("/v1/curriculos/encaixes-de-skill", json=CORPO)

        skill, experiencias, contexto = encaixador.chamadas[0]
        assert skill == "Redis"
        assert [e.indice for e in experiencias] == [0, 1]
        assert experiencias[0].responsabilidades == ("Mantive APIs de pagamento.",)
        assert contexto.termos_pessoais == ("Ana Souza", "ana@ex.com", "")

    @pytest.mark.parametrize(
        "alteracao",
        [
            {"skill": "  "},
            {"descricao_vaga": " "},
            {"idioma_alvo": "klingon"},
            {"experiencias": []},
            {"experiencias": [{"indice": -1, "cargo": "Dev", "empresa": "Acme", "responsabilidades": ["x"]}]},
        ],
    )
    def test_entrada_invalida_devolve_422(self, client: TestClient, alteracao):
        resposta = client.post("/v1/curriculos/encaixes-de-skill", json={**CORPO, **alteracao})

        assert resposta.status_code == 422

    def test_ia_indisponivel_devolve_502(self, client: TestClient, encaixador):
        encaixador._erro = RuntimeError("falhou")

        resposta = client.post("/v1/curriculos/encaixes-de-skill", json=CORPO)

        assert resposta.status_code == 502

    def test_sem_proposta_valida_devolve_lista_vazia(self, client: TestClient):
        corpo = {**CORPO, "experiencias": [{"indice": 0, "cargo": "Dev", "empresa": "Acme", "responsabilidades": []}]}

        resposta = client.post("/v1/curriculos/encaixes-de-skill", json=corpo)

        assert resposta.status_code == 200
        assert resposta.json() == {"propostas": []}
