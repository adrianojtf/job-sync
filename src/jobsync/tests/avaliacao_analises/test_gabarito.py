import json

import pytest

from jobsync.tests.avaliacao_analises.gabarito import (
    Gabarito,
    RequisitoEsperado,
    carregar_gabarito,
    carregar_gabaritos,
)


class TestRequisitoEsperado:
    def test_rejeita_importancia_desconhecida(self):
        with pytest.raises(ValueError):
            RequisitoEsperado(nome="Java", importancia="MUITO")

    def test_rejeita_situacao_desconhecida(self):
        with pytest.raises(ValueError):
            RequisitoEsperado(nome="Java", importancia="OBRIGATORIO", situacao_no_curriculo_base="TALVEZ")

    def test_rejeita_nome_vazio(self):
        with pytest.raises(ValueError):
            RequisitoEsperado(nome="  ", importancia="OBRIGATORIO")


class TestGabarito:
    def test_so_o_status_independente_entra_na_concordancia(self):
        requisitos = (RequisitoEsperado(nome="Java", importancia="OBRIGATORIO"),)

        independente = Gabarito("x", "pt", "independente", 10, requisitos)
        delegada = Gabarito("y", "pt", "delegada", 10, requisitos)

        assert independente.entra_na_concordancia is True
        assert delegada.entra_na_concordancia is False

    def test_rejeita_status_desconhecido(self):
        requisitos = (RequisitoEsperado(nome="Java", importancia="OBRIGATORIO"),)

        with pytest.raises(ValueError):
            Gabarito("x", "pt", "inventado", 10, requisitos)

    def test_rejeita_caso_sem_requisitos(self):
        with pytest.raises(ValueError):
            Gabarito("x", "pt", "independente", 10, ())


class TestCarregadorDeGabaritos:
    def test_carrega_um_arquivo_com_campos_opcionais(self, tmp_path):
        caminho = tmp_path / "caso-900.json"
        caminho.write_text(
            json.dumps(
                {
                    "caso": "900",
                    "idioma": "en",
                    "status_anotacao": "parcial",
                    "nota_atual": 40,
                    "senioridade": "SENIOR",
                    "requisitos": [
                        {"nome": "Java", "importancia": "OBRIGATORIO", "anos_minimos": 5, "grupo": "linguagem"},
                        {"nome": "Go", "importancia": "DESEJAVEL"},
                    ],
                }
            ),
            encoding="utf-8",
        )

        gabarito = carregar_gabarito(caminho)

        assert gabarito.caso == "900"
        assert gabarito.senioridade == "SENIOR"
        assert gabarito.requisitos[0].anos_minimos == 5
        assert gabarito.requisitos[0].grupo == "linguagem"
        assert gabarito.requisitos[1].profundidade is None

    def test_a_base_versionada_tem_os_oito_casos_validos(self):
        gabaritos = carregar_gabaritos()

        assert [g.caso for g in gabaritos] == ["001", "002", "003", "004", "005", "006", "007", "008"]
        assert all(g.requisitos for g in gabaritos)

    def test_a_base_versionada_separa_os_casos_independentes(self):
        gabaritos = carregar_gabaritos()

        independentes = [g.caso for g in gabaritos if g.entra_na_concordancia]

        assert independentes == ["002", "004", "006", "007"]

    def test_a_base_versionada_registra_as_notas_atuais_medidas(self):
        notas = {g.caso: g.nota_atual for g in carregar_gabaritos()}

        assert notas == {"001": 40, "002": 17, "003": 32, "004": 22, "005": 38, "006": 33, "007": 27, "008": 18}

    def test_a_base_versionada_nao_guarda_texto_de_vaga(self):
        tamanho_maximo = max(len(requisito.nome) for g in carregar_gabaritos() for requisito in g.requisitos)

        assert tamanho_maximo < 80
