import pytest

from jobsync.shared_kernel.adapters.variaveis_de_ambiente import (
    ler_decimal_positivo,
    ler_inteiro,
)


class TestLerInteiro:
    def test_devolve_o_padrao_quando_a_variavel_nao_existe(self):
        assert ler_inteiro({}, "JOBSYNC_X", padrao=128) == 128

    def test_devolve_o_padrao_quando_a_variavel_esta_em_branco(self):
        assert ler_inteiro({"JOBSYNC_X": "  "}, "JOBSYNC_X", padrao=128) == 128

    def test_le_o_valor_da_variavel(self):
        assert ler_inteiro({"JOBSYNC_X": " 64 "}, "JOBSYNC_X", padrao=128) == 64

    def test_aceita_o_minimo_informado(self):
        assert ler_inteiro({"JOBSYNC_X": "0"}, "JOBSYNC_X", padrao=2, minimo=0) == 0

    @pytest.mark.parametrize("valor", ["abc", "1.5", "0", "-2"])
    def test_valor_invalido_gera_erro_que_nomeia_a_variavel(self, valor):
        with pytest.raises(ValueError, match="JOBSYNC_X"):
            ler_inteiro({"JOBSYNC_X": valor}, "JOBSYNC_X", padrao=128)

    def test_valor_abaixo_do_minimo_gera_erro(self):
        with pytest.raises(ValueError, match="JOBSYNC_X"):
            ler_inteiro({"JOBSYNC_X": "-1"}, "JOBSYNC_X", padrao=2, minimo=0)


class TestLerDecimalPositivo:
    def test_devolve_o_padrao_quando_a_variavel_nao_existe(self):
        assert ler_decimal_positivo({}, "JOBSYNC_X", padrao=1200.0) == 1200.0

    def test_le_o_valor_da_variavel(self):
        assert ler_decimal_positivo({"JOBSYNC_X": "45.5"}, "JOBSYNC_X", padrao=1200.0) == 45.5

    @pytest.mark.parametrize("valor", ["abc", "0", "-1", "inf", "nan"])
    def test_valor_invalido_gera_erro_que_nomeia_a_variavel(self, valor):
        with pytest.raises(ValueError, match="JOBSYNC_X"):
            ler_decimal_positivo({"JOBSYNC_X": valor}, "JOBSYNC_X", padrao=1200.0)
