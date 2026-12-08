from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from jobsync.entrypoints.api.dependencies import obter_estruturador_de_experiencia
from jobsync.entrypoints.api.main import app
from jobsync.entrypoints.dependencies import obter_repositorio_perfil_estruturado
from jobsync.perfil_estruturado.adapters.perfil_estruturado_repository_fake import (
    PerfilEstruturadoRepositoryFake,
)
from jobsync.perfil_estruturado.domain.estruturar_experiencia_service import EstruturarExperienciaService


@pytest.fixture
def repositorio() -> PerfilEstruturadoRepositoryFake:
    return PerfilEstruturadoRepositoryFake()


@pytest.fixture
def client(repositorio) -> Generator[TestClient, None, None]:
    app.dependency_overrides[obter_repositorio_perfil_estruturado] = lambda: repositorio

    yield TestClient(app)

    app.dependency_overrides.pop(obter_repositorio_perfil_estruturado, None)


def _corpo(**overrides) -> dict:
    corpo = {
        "perfil_identificador": "adriano",
        "nome_completo": "Adriano Teixeira",
        "email": "adriano@email.com",
        "linkedin": "",
        "resumo_profissional": "Backend.",
        "experiencias": [
            {
                "empresa": "Starian",
                "cargo": "Dev",
                "periodo": "2024 - Atual",
                "descricao": "",
                "contexto": "ERP para construção civil.",
                "responsabilidades": ["Projetar telas"],
                "conquistas": [{"texto": "Atendi 1.000 usuários."}],
                "skills": ["Java", "Flyway"],
            }
        ],
        "tecnologias": ["Java"],
    }
    corpo.update(overrides)
    return corpo


class TestPerfilEstruturadoRouter:
    def test_put_grava_os_quatro_blocos_e_devolve_as_tecnologias_incluidas(self, client: TestClient, repositorio):
        resposta = client.put("/v1/perfil-estruturado/adriano", json=_corpo())

        assert resposta.status_code == 200
        corpo = resposta.json()
        experiencia = corpo["experiencias"][0]
        assert experiencia["contexto"] == "ERP para construção civil."
        assert experiencia["responsabilidades"] == ["Projetar telas"]
        assert experiencia["skills"] == [
            {"nome": "Java", "origem": "INFORMADA"},
            {"nome": "Flyway", "origem": "INFORMADA"},
        ]
        assert corpo["tecnologias"] == ["Java", "Flyway"]
        assert corpo["tecnologias_incluidas"] == ["Flyway"]
        assert repositorio.buscar_por_perfil("adriano").tecnologias == ("Java", "Flyway")

    def test_post_tambem_devolve_as_tecnologias_incluidas(self, client: TestClient):
        resposta = client.post("/v1/perfil-estruturado", json=_corpo())

        assert resposta.status_code == 200
        assert resposta.json()["tecnologias_incluidas"] == ["Flyway"]

    def test_contrato_anterior_sem_os_blocos_continua_aceito(self, client: TestClient):
        corpo = _corpo(
            experiencias=[{"empresa": "Starian", "cargo": "Dev", "periodo": "2024", "descricao": "Backend."}]
        )

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.status_code == 200
        experiencia = resposta.json()["experiencias"][0]
        assert (experiencia["contexto"], experiencia["responsabilidades"], experiencia["skills"]) == ("", [], [])
        assert resposta.json()["tecnologias_incluidas"] == []

    def test_skill_duplicada_na_experiencia_devolve_422(self, client: TestClient):
        corpo = _corpo()
        corpo["experiencias"][0]["skills"] = ["Java", "java"]

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.status_code == 422

    def test_get_devolve_os_blocos_gravados(self, client: TestClient):
        client.put("/v1/perfil-estruturado/adriano", json=_corpo())

        resposta = client.get("/v1/perfil-estruturado/adriano")

        assert resposta.json()["experiencias"][0]["skills"] == [
            {"nome": "Java", "origem": "INFORMADA"},
            {"nome": "Flyway", "origem": "INFORMADA"},
        ]
        assert resposta.json()["tecnologias_incluidas"] == []


class TestGravarElucidacoesNoPerfilRouter:
    def test_perfil_novo_sem_o_campo_fica_com_a_gravacao_ligada(self, client: TestClient):
        resposta = client.put("/v1/perfil-estruturado/adriano", json=_corpo())

        assert resposta.json()["gravar_elucidacoes_no_perfil"] is True

    def test_put_grava_a_configuracao_e_o_get_devolve(self, client: TestClient):
        client.put("/v1/perfil-estruturado/adriano", json=_corpo(gravar_elucidacoes_no_perfil=False))

        resposta = client.get("/v1/perfil-estruturado/adriano")

        assert resposta.json()["gravar_elucidacoes_no_perfil"] is False

    def test_put_sem_o_campo_nao_religa_a_configuracao(self, client: TestClient):
        client.put("/v1/perfil-estruturado/adriano", json=_corpo(gravar_elucidacoes_no_perfil=False))

        resposta = client.put("/v1/perfil-estruturado/adriano", json=_corpo(resumo_profissional="Novo."))

        assert resposta.json()["gravar_elucidacoes_no_perfil"] is False


class TestMigracaoDeExperienciasRouter:
    @pytest.fixture(autouse=True)
    def estruturador_sem_ia(self):
        app.dependency_overrides[obter_estruturador_de_experiencia] = lambda: EstruturarExperienciaService(None)

        yield

        app.dependency_overrides.pop(obter_estruturador_de_experiencia, None)

    def _salvar_perfil_legado(self, client: TestClient):
        corpo = _corpo(
            experiencias=[
                {
                    "empresa": "Starian",
                    "cargo": "Dev",
                    "periodo": "2024",
                    "descricao": "Context: ERP.\nKey Achievements:\n- Atendi 1.000 usuários\nTechnologies: Java | SQL",
                }
            ],
            tecnologias=[],
        )
        client.put("/v1/perfil-estruturado/adriano", json=corpo)

    def test_devolve_o_rascunho_com_os_blocos_sem_gravar(self, client: TestClient, repositorio):
        self._salvar_perfil_legado(client)

        resposta = client.post("/v1/perfil-estruturado/adriano/migracoes-de-experiencias")

        assert resposta.status_code == 200
        experiencia = resposta.json()["experiencias"][0]
        assert experiencia["contexto"] == "ERP."
        assert experiencia["conquistas"][0]["texto"] == "Atendi 1.000 usuários"
        assert experiencia["skills"] == [
            {"nome": "Java", "origem": "EXTRAIDA"},
            {"nome": "SQL", "origem": "EXTRAIDA"},
        ]
        assert experiencia["descricao"] == ""
        assert repositorio.buscar_por_perfil("adriano").experiencias[0].skills == ()

    def test_perfil_inexistente_devolve_404(self, client: TestClient):
        resposta = client.post("/v1/perfil-estruturado/outro/migracoes-de-experiencias")

        assert resposta.status_code == 404


class TestValidacaoDoPerfilRouter:
    def test_periodo_invalido_devolve_422_com_a_posicao_e_o_exemplo(self, client: TestClient, repositorio):
        corpo = _corpo()
        corpo["experiencias"][0]["periodo"] = "ontem"

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.status_code == 422
        assert "Experiência 1: período inválido" in resposta.json()["detail"]
        assert "Mar 2024 - Atual" in resposta.json()["detail"]
        assert repositorio.buscar_por_perfil("adriano") is None

    def test_post_tambem_recusa_ano_de_certificacao_invalido(self, client: TestClient):
        corpo = _corpo(certificacoes=[{"nome": "AWS", "instituicao": "Amazon", "ano": "23"}])

        resposta = client.post("/v1/perfil-estruturado", json=corpo)

        assert resposta.status_code == 422
        assert "Certificação 1: ano inválido" in resposta.json()["detail"]

    def test_mais_de_quinze_experiencias_devolvem_422(self, client: TestClient):
        experiencia = _corpo()["experiencias"][0]
        corpo = _corpo(experiencias=[{**experiencia, "empresa": f"Empresa {n}"} for n in range(16)])

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.status_code == 422
        assert "no máximo 15 itens" in resposta.json()["detail"]

    def test_dados_validos_continuam_aceitos(self, client: TestClient):
        corpo = _corpo()
        corpo["experiencias"][0]["periodo"] = "Mar 2024 - Atual"

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.status_code == 200


class TestQualidadeDoCurriculoNoPerfilRouter:
    def test_skills_com_origem_sao_gravadas_e_devolvidas(self, client: TestClient, repositorio):
        corpo = _corpo()
        corpo["experiencias"][0]["skills"] = [
            {"nome": "Java", "origem": "INFORMADA"},
            {"nome": "Kafka", "origem": "ADICIONADA_ATS"},
            {"nome": "Flyway", "origem": "EXTRAIDA"},
        ]

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.status_code == 200
        assert resposta.json()["experiencias"][0]["skills"] == corpo["experiencias"][0]["skills"]
        assert [s.origem.name for s in repositorio.buscar_por_perfil("adriano").experiencias[0].skills] == [
            "INFORMADA",
            "ADICIONADA_ATS",
            "EXTRAIDA",
        ]

    def test_skill_em_texto_simples_continua_aceita_como_informada(self, client: TestClient):
        resposta = client.put("/v1/perfil-estruturado/adriano", json=_corpo())

        assert resposta.json()["experiencias"][0]["skills"][0] == {"nome": "Java", "origem": "INFORMADA"}

    def test_origem_de_skill_desconhecida_devolve_422(self, client: TestClient):
        corpo = _corpo()
        corpo["experiencias"][0]["skills"] = [{"nome": "Java", "origem": "PALPITE"}]

        assert client.put("/v1/perfil-estruturado/adriano", json=corpo).status_code == 422

    def test_sinonimos_na_mesma_experiencia_devolvem_422(self, client: TestClient):
        corpo = _corpo()
        corpo["experiencias"][0]["skills"] = ["Postgres", "PostgreSQL"]

        assert client.put("/v1/perfil-estruturado/adriano", json=corpo).status_code == 422

    def test_tipo_e_produtos_da_experiencia_sao_gravados_e_devolvidos(self, client: TestClient):
        corpo = _corpo()
        corpo["experiencias"][0].update(tipo="PROJETO_PESSOAL", produtos=["Portal do Cliente"])

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        experiencia = resposta.json()["experiencias"][0]
        assert experiencia["tipo"] == "PROJETO_PESSOAL"
        assert experiencia["produtos"] == ["Portal do Cliente"]

    def test_experiencia_sem_tipo_e_emprego_e_sem_produtos(self, client: TestClient):
        experiencia = client.put("/v1/perfil-estruturado/adriano", json=_corpo()).json()["experiencias"][0]

        assert experiencia["tipo"] == "EMPREGO"
        assert experiencia["produtos"] == []

    def test_tipo_de_experiencia_desconhecido_devolve_422(self, client: TestClient):
        corpo = _corpo()
        corpo["experiencias"][0]["tipo"] = "HOBBY"

        assert client.put("/v1/perfil-estruturado/adriano", json=corpo).status_code == 422

    def test_titulo_e_contato_sao_gravados_e_devolvidos(self, client: TestClient, repositorio):
        corpo = _corpo(
            titulo_profissional="Engenheiro de Software Backend",
            contato={"telefone": "+55 11 99999-0000", "cidade": "São Paulo", "uf": "SP"},
        )

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.json()["titulo_profissional"] == "Engenheiro de Software Backend"
        assert resposta.json()["contato"] == {"telefone": "+55 11 99999-0000", "cidade": "São Paulo", "uf": "SP"}
        assert repositorio.buscar_por_perfil("adriano").contato.localizacao == "São Paulo, SP"
        assert client.get("/v1/perfil-estruturado/adriano").json()["contato"]["uf"] == "SP"

    def test_perfil_sem_titulo_nem_contato_devolve_vazios(self, client: TestClient):
        resposta = client.put("/v1/perfil-estruturado/adriano", json=_corpo())

        assert resposta.json()["titulo_profissional"] == ""
        assert resposta.json()["contato"] == {"telefone": "", "cidade": "", "uf": ""}

    def test_idioma_com_nivel_cefr_e_devolvido_sem_converter_o_nivel_antigo(self, client: TestClient):
        corpo = _corpo(idiomas=[{"idioma": "Inglês", "nivel": "INTERMEDIARIO", "nivel_cefr": "B2"}])

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.json()["idiomas"] == [{"idioma": "Inglês", "nivel": "INTERMEDIARIO", "nivel_cefr": "B2"}]

    def test_idioma_sem_nivel_cefr_devolve_nulo(self, client: TestClient):
        corpo = _corpo(idiomas=[{"idioma": "Inglês", "nivel": "INTERMEDIARIO"}])

        resposta = client.put("/v1/perfil-estruturado/adriano", json=corpo)

        assert resposta.json()["idiomas"][0]["nivel_cefr"] is None

    def test_nivel_cefr_invalido_devolve_422(self, client: TestClient):
        corpo = _corpo(idiomas=[{"idioma": "Inglês", "nivel": "INTERMEDIARIO", "nivel_cefr": "B3"}])

        assert client.put("/v1/perfil-estruturado/adriano", json=corpo).status_code == 422
