import json
from pathlib import Path

import pytest

from jobsync.shared_kernel.domain.periodo import Periodo, PeriodoInvalido, validar_ano

CASOS = json.loads(
    (Path(__file__).resolve().parents[4] / "frontend/src/shared/formulario-curriculo/periodo.casos.json").read_text(
        encoding="utf-8"
    )
)
PERIODOS_VALIDOS = [c for c in CASOS["periodos"] if c["valido"]]
PERIODOS_INVALIDOS = [c for c in CASOS["periodos"] if not c["valido"]]


class TestPeriodo:
    @pytest.mark.parametrize("caso", PERIODOS_VALIDOS, ids=lambda c: c["texto"])
    def test_le_o_inicio_e_o_fim_da_tabela_compartilhada(self, caso):
        periodo = Periodo.ler(caso["texto"])

        assert periodo.inicio == tuple(caso["inicio"])
        assert periodo.fim == (None if caso["fim"] is None else tuple(caso["fim"]))
        assert periodo.atual is (caso["fim"] is None)

    @pytest.mark.parametrize("caso", PERIODOS_INVALIDOS, ids=lambda c: c["texto"])
    def test_recusa_os_periodos_invalidos_da_tabela_compartilhada(self, caso):
        with pytest.raises(PeriodoInvalido):
            Periodo.ler(caso["texto"])

    def test_a_mensagem_de_erro_traz_exemplos_do_formato(self):
        with pytest.raises(PeriodoInvalido) as erro:
            Periodo.ler("ontem")

        assert "Mar 2024 - Atual" in str(erro.value)
        assert "2020 - 2022" in str(erro.value)

    def test_periodo_invalido_e_um_value_error(self):
        assert issubclass(PeriodoInvalido, ValueError)

    def test_ano_inicial_e_o_ano_do_inicio(self):
        assert Periodo.ler("Mar 2026 - Atual").ano_inicial == 2026


class TestValidarAno:
    @pytest.mark.parametrize("caso", CASOS["anos"], ids=lambda c: c["texto"])
    def test_tabela_compartilhada_de_anos(self, caso):
        if caso["valido"]:
            validar_ano(caso["texto"])
        else:
            with pytest.raises(PeriodoInvalido):
                validar_ano(caso["texto"])


class TestPeriodoFormatado:
    @pytest.mark.parametrize(
        ("texto", "idioma", "esperado"),
        [
            ("Mar 2024 - Present", "pt", "Mar 2024 - Atual"),
            ("Mar 2024 - Atual", "en", "Mar 2024 - Present"),
            ("Fev 2021 - Atual", "en", "Feb 2021 - Present"),
            ("03/2020 - 12/2022", "pt", "Mar 2020 - Dez 2022"),
            ("03/2020 - 12/2022", "en", "Mar 2020 - Dec 2022"),
            ("Mai 2019 - Ago 2020", "en", "May 2019 - Aug 2020"),
            ("2020 - 2022", "pt", "2020 - 2022"),
            ("2020 - Presente", "en", "2020 - Present"),
            ("2020", "en", "2020"),
            ("Mar 2024", "pt", "Mar 2024"),
            ("Mar 2024 - Atual", "pt-BR", "Mar 2024 - Atual"),
            ("Mar 2024 - Atual", "fr", "Mar 2024 - Atual"),
        ],
    )
    def test_formata_o_periodo_no_idioma_alvo(self, texto, idioma, esperado):
        periodo = Periodo.ler(texto)

        assert periodo.formatar(idioma) == esperado

    def test_formatar_nao_altera_as_datas_do_periodo(self):
        periodo = Periodo.ler("Fev 2021 - Atual")

        periodo.formatar("en")

        assert periodo.inicio == (2021, 2)
        assert periodo.fim is None
