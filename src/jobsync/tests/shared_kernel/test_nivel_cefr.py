import pytest

from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr


class TestNivelCefr:
    def test_os_seis_niveis_seguem_a_ordem_do_quadro_europeu(self):
        niveis = [NivelCefr.C2, NivelCefr.A2, NivelCefr.B1, NivelCefr.C1, NivelCefr.A1, NivelCefr.B2]

        assert sorted(niveis) == [
            NivelCefr.A1,
            NivelCefr.A2,
            NivelCefr.B1,
            NivelCefr.B2,
            NivelCefr.C1,
            NivelCefr.C2,
        ]

    def test_compara_com_menor_e_maior_ou_igual(self):
        assert NivelCefr.B1 < NivelCefr.B2
        assert NivelCefr.C1 >= NivelCefr.B2
        assert NivelCefr.B2 >= NivelCefr.B2
        assert not NivelCefr.A2 > NivelCefr.B1

    @pytest.mark.parametrize(("texto", "esperado"), [("B2", NivelCefr.B2), (" c1 ", NivelCefr.C1), ("a1", NivelCefr.A1)])
    def test_le_o_nivel_sem_diferenciar_caixa_nem_espacos(self, texto, esperado):
        assert NivelCefr.ler(texto) is esperado

    @pytest.mark.parametrize("texto", ["", "B3", "Intermediário", "D1"])
    def test_recusa_texto_que_nao_e_um_nivel(self, texto):
        with pytest.raises(ValueError, match="CEFR"):
            NivelCefr.ler(texto)

    def test_o_valor_e_o_texto_do_nivel(self):
        assert NivelCefr.B2.value == "B2"
