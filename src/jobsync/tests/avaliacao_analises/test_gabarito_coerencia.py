import json

import pytest

from jobsync.curriculo.domain.avaliacao_coerencia import TipoSecaoAvaliada
from jobsync.tests.avaliacao_analises.gabarito_coerencia import (
    CasoDeCoerencia,
    SecaoEsperada,
    carregar_casos_de_coerencia,
)


def _escrever(diretorio, nome, conteudo):
    (diretorio / nome).write_text(json.dumps(conteudo), encoding="utf-8")


def _caso(**sobrescritas):
    base = {
        "id": "c99",
        "descricao": "Caso de teste.",
        "base_do_perfil": "Dev Python na Acme (2020 - 2022).",
        "descricao_vaga": "Vaga de backend.",
        "secoes": [
            {
                "tipo": "resumo",
                "rotulo": "Resumo",
                "texto": "Dev Python.",
                "esperado": "ok",
            }
        ],
    }
    base.update(sobrescritas)
    return base


class TestCarregarCasosDeCoerencia:
    def test_carrega_um_caso_com_suas_secoes_esperadas(self, tmp_path):
        _escrever(tmp_path, "caso-c99.json", _caso())

        casos = carregar_casos_de_coerencia(tmp_path)

        assert casos == [
            CasoDeCoerencia(
                id="c99",
                descricao="Caso de teste.",
                base_do_perfil="Dev Python na Acme (2020 - 2022).",
                descricao_vaga="Vaga de backend.",
                secoes=(
                    SecaoEsperada(
                        tipo=TipoSecaoAvaliada.RESUMO,
                        rotulo="Resumo",
                        texto="Dev Python.",
                        sinalizar=False,
                    ),
                ),
            )
        ]

    def test_esperado_sinalizar_vira_flag(self, tmp_path):
        caso = _caso()
        caso["secoes"][0]["esperado"] = "sinalizar"
        _escrever(tmp_path, "caso-c99.json", caso)

        assert carregar_casos_de_coerencia(tmp_path)[0].secoes[0].sinalizar is True

    @pytest.mark.parametrize("esperado", ["talvez", "", None])
    def test_rejeita_esperado_desconhecido(self, tmp_path, esperado):
        caso = _caso()
        caso["secoes"][0]["esperado"] = esperado
        _escrever(tmp_path, "caso-c99.json", caso)

        with pytest.raises(ValueError, match="esperado"):
            carregar_casos_de_coerencia(tmp_path)

    def test_rejeita_tipo_de_secao_desconhecido(self, tmp_path):
        caso = _caso()
        caso["secoes"][0]["tipo"] = "capa"
        _escrever(tmp_path, "caso-c99.json", caso)

        with pytest.raises(ValueError, match="tipo"):
            carregar_casos_de_coerencia(tmp_path)

    def test_rejeita_caso_sem_secoes(self, tmp_path):
        _escrever(tmp_path, "caso-c99.json", _caso(secoes=[]))

        with pytest.raises(ValueError, match="seção"):
            carregar_casos_de_coerencia(tmp_path)


class TestGabaritosVersionados:
    def test_ha_o_rascunho_fiel_a_experiencia_inventada_e_a_contradicao_de_anos(self):
        casos = {caso.id: caso for caso in carregar_casos_de_coerencia()}

        assert set(casos) == {"c01-rascunho-fiel", "c02-experiencia-inventada", "c03-contradicao-de-anos"}

    def test_o_rascunho_fiel_nao_espera_nenhuma_sinalizacao(self):
        fiel = next(c for c in carregar_casos_de_coerencia() if c.id == "c01-rascunho-fiel")

        assert not any(secao.sinalizar for secao in fiel.secoes)

    def test_os_casos_ruins_esperam_sinalizacao_exatamente_onde_esta_o_problema(self):
        casos = {caso.id: caso for caso in carregar_casos_de_coerencia()}

        inventado = [s.tipo for s in casos["c02-experiencia-inventada"].secoes if s.sinalizar]
        contradicao = [s.tipo for s in casos["c03-contradicao-de-anos"].secoes if s.sinalizar]

        assert inventado == [TipoSecaoAvaliada.EXPERIENCIA]
        assert contradicao == [TipoSecaoAvaliada.RASCUNHO_INTEIRO]
