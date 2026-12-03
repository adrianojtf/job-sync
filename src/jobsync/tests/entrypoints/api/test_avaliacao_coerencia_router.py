from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from jobsync.curriculo.domain.avaliacao_coerencia import (
    ACAO_SEM_CORRESPONDENCIA,
    AvaliacaoCoerencia,
    AvaliacaoSecao,
    DimensaoCoerencia,
    TipoSecaoAvaliada,
)
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import (
    AvaliacaoCoerenciaIndisponivel,
    PerfilDeOrigemNaoEncontrado,
)
from jobsync.entrypoints.api import dependencies
from jobsync.entrypoints.api.dependencies import (
    obter_repositorio_perfil_estruturado,
    obter_service_avaliar_coerencia,
)
from jobsync.entrypoints.api.main import app
from jobsync.shared_kernel.domain import ResultadoDimensaoAvaliacao

URL = "/v1/curriculos/avaliacoes-coerencia"


def _resultado(score: int, nivel: str = "adequado", confianca: float = 0.8) -> ResultadoDimensaoAvaliacao:
    return ResultadoDimensaoAvaliacao(score=score, nivel=nivel, confianca=confianca)


def _avaliacao() -> AvaliacaoCoerencia:
    return AvaliacaoCoerencia(
        secoes=(
            AvaliacaoSecao(
                tipo=TipoSecaoAvaliada.RESUMO,
                rotulo="Resumo",
                dimensoes={
                    DimensaoCoerencia.FIDELIDADE_PERFIL: _resultado(90, "fiel"),
                    DimensaoCoerencia.ADERENCIA_VAGA: _resultado(80, "boa aderencia"),
                },
            ),
            AvaliacaoSecao(
                tipo=TipoSecaoAvaliada.EXPERIENCIA,
                rotulo="Experiência: Dev na Acme",
                dimensoes={
                    DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS: _resultado(20, "implausivel"),
                    DimensaoCoerencia.ADERENCIA_VAGA: _resultado(90),
                },
                sem_correspondencia_no_perfil=True,
            ),
        )
    )


def _corpo(**ajustes) -> dict:
    corpo = {
        "perfil_identificador": "perfil-1",
        "descricao_vaga": "Vaga de backend com Python.",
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
                    "conquistas": ["Reduzi custos."],
                    "contexto": "",
                }
            ],
        },
    }
    return {**corpo, **ajustes}


class ServicoFake:
    def __init__(self, avaliacao=None, erro: Exception | None = None) -> None:
        self.avaliacao = avaliacao
        self.erro = erro
        self.entradas = []

    def executar(self, input_dto):
        self.entradas.append(input_dto)
        if self.erro is not None:
            raise self.erro
        return self.avaliacao


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    yield TestClient(app)
    app.dependency_overrides.pop(obter_service_avaliar_coerencia, None)
    app.dependency_overrides.pop(obter_repositorio_perfil_estruturado, None)


def _usar(servico: ServicoFake) -> ServicoFake:
    app.dependency_overrides[obter_service_avaliar_coerencia] = lambda: servico
    return servico


class TestAvaliacaoCoerenciaRouter:
    def test_devolve_o_score_geral_e_as_secoes_com_dimensoes_e_acoes(self, client: TestClient):
        _usar(ServicoFake(_avaliacao()))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 200
        dados = response.json()
        assert dados["score_geral"] == _avaliacao().score_geral
        resumo, experiencia = dados["secoes"]
        assert resumo == {
            "tipo": "resumo",
            "rotulo": "Resumo",
            "score": 85,
            "sinalizada": False,
            "dimensoes": {
                "fidelidade_perfil": {"score": 90, "nivel": "fiel", "confianca": 0.8},
                "aderencia_vaga": {"score": 80, "nivel": "boa aderencia", "confianca": 0.8},
            },
            "acoes_sugeridas": [],
        }
        assert experiencia["tipo"] == "experiencia"
        assert experiencia["sinalizada"] is True
        assert set(experiencia["dimensoes"]) == {"plausibilidade_conquistas", "aderencia_vaga"}
        assert ACAO_SEM_CORRESPONDENCIA in experiencia["acoes_sugeridas"]

    def test_repassa_perfil_vaga_idioma_e_o_rascunho_editado_ao_servico(self, client: TestClient):
        servico = _usar(ServicoFake(_avaliacao()))

        client.post(URL, json=_corpo(idioma_alvo="en"))

        entrada = servico.entradas[0]
        assert entrada.perfil_identificador == "perfil-1"
        assert entrada.descricao_vaga == "Vaga de backend com Python."
        assert entrada.idioma_alvo == "en"
        assert entrada.rascunho.nome_completo == "Ana Souza"
        assert entrada.rascunho.experiencias[0].conquistas == ("Reduzi custos.",)

    def test_o_idioma_alvo_padrao_e_portugues(self, client: TestClient):
        servico = _usar(ServicoFake(_avaliacao()))
        corpo = _corpo()
        del corpo["idioma_alvo"]

        client.post(URL, json=corpo)

        assert servico.entradas[0].idioma_alvo == "pt"

    @pytest.mark.parametrize(
        "ajuste",
        [
            {"descricao_vaga": "   "},
            {"descricao_vaga": ""},
            {"perfil_identificador": ""},
            {"curriculo_em_edicao": None},
        ],
    )
    def test_corpo_invalido_devolve_422_sem_chamar_o_servico(self, client: TestClient, ajuste):
        servico = _usar(ServicoFake(_avaliacao()))

        response = client.post(URL, json=_corpo(**ajuste))

        assert response.status_code == 422
        assert response.json()["title"] == "Requisição inválida"
        assert servico.entradas == []

    @pytest.mark.parametrize("campo", ["perfil_identificador", "descricao_vaga", "curriculo_em_edicao"])
    def test_campo_obrigatorio_ausente_devolve_422(self, client: TestClient, campo):
        _usar(ServicoFake(_avaliacao()))
        corpo = _corpo()
        del corpo[campo]

        response = client.post(URL, json=corpo)

        assert response.status_code == 422

    def test_rascunho_invalido_devolve_422(self, client: TestClient):
        servico = _usar(ServicoFake(_avaliacao()))
        corpo = _corpo()
        corpo["curriculo_em_edicao"]["nome_completo"] = "  "

        response = client.post(URL, json=corpo)

        assert response.status_code == 422
        assert "nome completo" in response.json()["detail"].lower()
        assert servico.entradas == []

    def test_recusa_do_servico_vira_422_com_a_mensagem(self, client: TestClient):
        _usar(ServicoFake(erro=ValueError("A avaliação exige um rascunho com experiências estruturadas.")))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 422
        assert "experiências estruturadas" in response.json()["detail"]

    def test_perfil_inexistente_devolve_404(self, client: TestClient):
        _usar(ServicoFake(erro=PerfilDeOrigemNaoEncontrado()))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 404
        assert response.json()["title"] == "Perfil não encontrado"
        assert response.json()["status"] == 404

    def test_provedor_indisponivel_devolve_502_em_problem_details(self, client: TestClient):
        _usar(ServicoFake(erro=AvaliacaoCoerenciaIndisponivel()))

        response = client.post(URL, json=_corpo())

        assert response.status_code == 502
        assert response.json()["title"] == "Avaliação de coerência indisponível"
        assert response.json()["detail"] == "O serviço de avaliação de coerência está indisponível."

    def test_sem_chave_do_jev_devolve_502_e_nao_500(self, client: TestClient):
        app.dependency_overrides[obter_repositorio_perfil_estruturado] = lambda: MagicMock()
        with patch.object(dependencies, "ClienteJev", side_effect=ValueError("TYPESAFE_API_KEY não configurada.")):
            response = client.post(URL, json=_corpo())

        assert response.status_code == 502
        assert response.json()["title"] == "Avaliação de coerência indisponível"

    def test_perfil_de_outra_pessoa_devolve_403(self, client: TestClient, como_perfil):
        servico = _usar(ServicoFake(_avaliacao()))
        como_perfil("meu-perfil")

        response = client.post(URL, json=_corpo(perfil_identificador="perfil-de-outra-pessoa"))

        assert response.status_code == 403
        assert servico.entradas == []

    def test_openapi_documenta_sucesso_e_erros(self, client: TestClient):
        openapi = client.get("/openapi.json").json()
        operacao = openapi["paths"][URL]["post"]

        assert operacao["summary"]
        for codigo in ("200", "404", "422", "502"):
            assert codigo in operacao["responses"]
        esquema = openapi["components"]["schemas"]["AvaliacaoCoerenciaResponse"]
        assert set(esquema["properties"]) == {"score_geral", "secoes"}

    def test_o_schema_de_resposta_traz_exemplo_e_descricao_por_campo(self, client: TestClient):
        esquemas = client.get("/openapi.json").json()["components"]["schemas"]

        secao = esquemas["AvaliacaoSecaoCoerenciaResponse"]["properties"]
        assert set(secao) == {"tipo", "rotulo", "score", "sinalizada", "dimensoes", "acoes_sugeridas"}
        assert all("description" in campo for campo in secao.values())
        assert "example" in esquemas["AvaliacaoCoerenciaResponse"]


class TestComposicaoDoServicoDeCoerencia:
    def test_monta_o_servico_com_o_executor_unico_do_processo(self):
        with patch.object(dependencies, "obter_cliente_jev"):
            servico = dependencies.obter_service_avaliar_coerencia(repositorio=MagicMock())

        assert servico._executor is dependencies.obter_executor_de_tarefas()
