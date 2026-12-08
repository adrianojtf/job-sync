"""Testes dos endpoints de elucidação guiada por ATS (JOB-0049)."""
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.curriculo.domain.elucidacao import ItemElucidado, PerguntaDeElucidacao
from jobsync.curriculo.domain.elucidacao_ports import (
    GeradorDePerguntasDeElucidacaoPort,
    RedatorDeElucidacaoPort,
)
from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.service_layer.gerar_perguntas_de_elucidacao import GerarPerguntasDeElucidacao
from jobsync.curriculo.service_layer.redigir_elucidacao import RedigirElucidacao
from jobsync.entrypoints.api.dependencies import (
    obter_service_gerar_perguntas_de_elucidacao,
    obter_service_redigir_elucidacao,
)
from jobsync.entrypoints.api.main import app


class GeradorFake(GeradorDePerguntasDeElucidacaoPort):
    def __init__(self, erro: Exception | None = None):
        self._erro = erro
        self.chamadas = []

    def gerar(self, achado, experiencia, contexto):
        self.chamadas.append((achado, experiencia, contexto))
        if self._erro:
            raise self._erro
        return (PerguntaDeElucidacao("Como você usou Kafka?"), PerguntaDeElucidacao("Houve resultado?", obrigatoria=False))


class RedatorFake(RedatorDeElucidacaoPort):
    def __init__(self, itens=None, erro: Exception | None = None):
        self._itens = itens if itens is not None else (
            ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka em eventos."),
            ItemElucidado(DestinoDoConteudo.SKILL, "Kafka"),
        )
        self._erro = erro
        self.chamadas = []

    def redigir(self, achado, experiencia, respostas, contexto):
        self.chamadas.append((achado, experiencia, respostas, contexto))
        if self._erro:
            raise self._erro
        return self._itens


ACHADO = {
    "requisito": "Kafka",
    "lacuna_real": False,
    "destino": "RESPONSABILIDADE",
    "tipo_evidencia": "USO",
    "indice_experiencia": 0,
}
EXPERIENCIA = {
    "cargo": "Dev",
    "empresa": "Acme",
    "periodo": "2022 - Atual",
    "conquistas": ["Reduzi custos em 20%."],
    "contexto": "Time de pagamentos.",
    "responsabilidades": ["Manter APIs."],
    "skills": ["Java"],
}
BASE = {
    "descricao_vaga": "Vaga de backend com Kafka.",
    "cargo_alvo": "Engenheiro Backend",
    "idioma_alvo": "pt",
    "nome_completo": "Ana Souza",
    "email": "ana@ex.com",
    "achado": ACHADO,
    "experiencia": EXPERIENCIA,
}
RESPOSTAS = {"respostas": [{"pergunta": "Como você usou Kafka?", "resposta": "Usei em eventos."}]}


@pytest.fixture
def gerador() -> GeradorFake:
    return GeradorFake()


@pytest.fixture
def redator() -> RedatorFake:
    return RedatorFake()


@pytest.fixture
def client(gerador, redator) -> Generator[TestClient, None, None]:
    app.dependency_overrides[obter_service_gerar_perguntas_de_elucidacao] = lambda: GerarPerguntasDeElucidacao(gerador)
    app.dependency_overrides[obter_service_redigir_elucidacao] = lambda: RedigirElucidacao(redator)

    yield TestClient(app)

    app.dependency_overrides.pop(obter_service_gerar_perguntas_de_elucidacao, None)
    app.dependency_overrides.pop(obter_service_redigir_elucidacao, None)


class TestPostElucidacoes:
    def test_devolve_as_perguntas_com_obrigatoriedade(self, client: TestClient):
        resposta = client.post("/v1/curriculos/elucidacoes", json=BASE)

        assert resposta.status_code == 200
        assert resposta.json()["perguntas"] == [
            {"texto": "Como você usou Kafka?", "obrigatoria": True},
            {"texto": "Houve resultado?", "obrigatoria": False},
        ]

    def test_entrega_achado_experiencia_e_termos_pessoais_ao_servico(self, client: TestClient, gerador):
        client.post("/v1/curriculos/elucidacoes", json=BASE)

        achado, experiencia, contexto = gerador.chamadas[0]
        assert achado.requisito == "Kafka"
        assert achado.destino is DestinoDoConteudo.RESPONSABILIDADE
        assert experiencia.empresa == "Acme"
        assert contexto.termos_pessoais == ("Ana Souza", "ana@ex.com", "")
        assert contexto.cargo_alvo == "Engenheiro Backend"

    def test_aceita_achado_sem_experiencia(self, client: TestClient, gerador):
        corpo = {**BASE, "experiencia": None}

        resposta = client.post("/v1/curriculos/elucidacoes", json=corpo)

        assert resposta.status_code == 200
        assert gerador.chamadas[0][1] is None

    @pytest.mark.parametrize(
        "alteracao",
        [
            {"descricao_vaga": "  "},
            {"idioma_alvo": "klingon"},
            {"achado": {**ACHADO, "destino": "INVENTADO"}},
            {"achado": {**ACHADO, "requisito": " "}},
            {"experiencia": {**EXPERIENCIA, "cargo": ""}},
        ],
    )
    def test_entrada_invalida_devolve_422(self, client: TestClient, alteracao):
        resposta = client.post("/v1/curriculos/elucidacoes", json={**BASE, **alteracao})

        assert resposta.status_code == 422

    def test_ia_indisponivel_devolve_502(self, client: TestClient, gerador):
        gerador._erro = RuntimeError("falhou")

        resposta = client.post("/v1/curriculos/elucidacoes", json=BASE)

        assert resposta.status_code == 502


class TestPostElucidacoesRascunhos:
    def test_devolve_os_itens_com_destino(self, client: TestClient):
        resposta = client.post("/v1/curriculos/elucidacoes/rascunhos", json={**BASE, **RESPOSTAS})

        assert resposta.status_code == 200
        assert resposta.json()["itens"] == [
            {"destino": "RESPONSABILIDADE", "texto": "Usei Kafka em eventos.", "substitui": None},
            {"destino": "SKILL", "texto": "Kafka", "substitui": None},
        ]

    def test_devolve_o_item_existente_que_o_texto_edita(self, client: TestClient, redator):
        redator._itens = (
            ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Mantive APIs com Kafka.", "Manter APIs."),
        )

        resposta = client.post("/v1/curriculos/elucidacoes/rascunhos", json={**BASE, **RESPOSTAS})

        assert resposta.json()["itens"] == [
            {"destino": "RESPONSABILIDADE", "texto": "Mantive APIs com Kafka.", "substitui": "Manter APIs."}
        ]

    def test_entrega_as_respostas_ao_servico(self, client: TestClient, redator):
        client.post("/v1/curriculos/elucidacoes/rascunhos", json={**BASE, **RESPOSTAS})

        respostas = redator.chamadas[0][2]
        assert [(r.pergunta, r.resposta) for r in respostas] == [("Como você usou Kafka?", "Usei em eventos.")]

    def test_sem_resposta_preenchida_devolve_422(self, client: TestClient):
        corpo = {**BASE, "respostas": [{"pergunta": "Como usou?", "resposta": "  "}]}

        resposta = client.post("/v1/curriculos/elucidacoes/rascunhos", json=corpo)

        assert resposta.status_code == 422

    def test_sem_o_campo_respostas_devolve_422(self, client: TestClient):
        assert client.post("/v1/curriculos/elucidacoes/rascunhos", json=BASE).status_code == 422

    def test_numero_inventado_pela_ia_e_descartado(self, client: TestClient, redator):
        redator._itens = (ItemElucidado(DestinoDoConteudo.CONQUISTA, "Reduzi a latência em 45%."),)

        resposta = client.post("/v1/curriculos/elucidacoes/rascunhos", json={**BASE, **RESPOSTAS})

        assert resposta.json()["itens"] == []

    def test_ia_indisponivel_devolve_502(self, client: TestClient, redator):
        redator._erro = RuntimeError("falhou")

        resposta = client.post("/v1/curriculos/elucidacoes/rascunhos", json={**BASE, **RESPOSTAS})

        assert resposta.status_code == 502
