import pytest

from jobsync.curriculo.domain.titulo_do_curriculo import TituloDoCurriculo


class TestTituloDoCurriculo:
    def test_usa_o_cargo_alvo_quando_o_candidato_exerceu_o_cargo(self):
        titulo = TituloDoCurriculo.derivar("Engenheiro de Software", ["Engenheiro de Software"])

        assert titulo == "Engenheiro de Software"

    def test_aceita_cargo_exercido_mais_especifico_que_o_alvo(self):
        titulo = TituloDoCurriculo.derivar("Desenvolvedor Backend", ["Desenvolvedor Backend Python"])

        assert titulo == "Desenvolvedor Backend"

    def test_mantem_a_senioridade_do_alvo_quando_um_cargo_exercido_a_tem(self):
        titulo = TituloDoCurriculo.derivar("Engenheiro de Software Sênior", ["Engenheiro de Software Sênior"])

        assert titulo == "Engenheiro de Software Sênior"

    def test_remove_a_senioridade_que_o_candidato_nunca_exerceu(self):
        titulo = TituloDoCurriculo.derivar("Engenheiro de Software Sênior", ["Engenheiro de Software Pleno"])

        assert titulo == "Engenheiro de Software"

    def test_cargo_nao_exercido_cai_no_titulo_do_perfil(self):
        titulo = TituloDoCurriculo.derivar(
            "Gerente de Produto", ["Desenvolvedor Backend"], titulo_do_perfil="Engenheiro de Dados"
        )

        assert titulo == "Engenheiro de Dados"

    def test_cargo_nao_exercido_sem_titulo_no_perfil_cai_no_cargo_mais_recente(self):
        titulo = TituloDoCurriculo.derivar("Gerente de Produto", ["Desenvolvedor Backend", "Estagiário"])

        assert titulo == "Desenvolvedor Backend"

    @pytest.mark.parametrize("cargo_alvo", ["", "   "])
    def test_sem_cargo_alvo_cai_no_titulo_do_perfil(self, cargo_alvo):
        titulo = TituloDoCurriculo.derivar(cargo_alvo, ["Desenvolvedor Backend"], titulo_do_perfil="Dev Python")

        assert titulo == "Dev Python"

    def test_sem_nenhum_dado_nao_inventa_titulo(self):
        assert TituloDoCurriculo.derivar("Gerente de Produto", []) == ""

    def test_ignora_caixa_e_acento_na_comparacao(self):
        titulo = TituloDoCurriculo.derivar("ENGENHEIRO DE SOFTWARE", ["engenheiro de software"])

        assert titulo == "ENGENHEIRO DE SOFTWARE"
