from datetime import date

import pytest

from jobsync.ats_score.domain.anos_de_experiencia import CalculadorDeAnosDeExperiencia

HOJE = date(2026, 11, 30)

CURRICULO_DO_AUTOR = """\
EXPERIENCE
Starian Mar 2026 - Present
Software Engineer
Context: ERP financial modules.
SIPPulse - High-Performance NGN SIP Solutions Nov 2022 - Mar 2026
Software Engineer
Context: VoIP billing and 500,000 daily users.
SIPPulse - High-Performance NGN SIP Solutions Dec 2020 - Nov 2022
Junior Software Developer
SIPPulse - High-Performance NGN SIP Solutions Nov 2018 - Dec 2020
Technical Support Specialist
Context: developed internal tools in Java, Python, and Shell Script.
Dígitro Tecnologia Jul 2014 - Oct 2018
Technical Support Specialist
EDUCATION
Estácio Jun 2022 - Jun 2024
Systems Analysis and Development - Associate Degree
IFSC Dec 2013 - Dec 2015
Telecommunications Technician - Technical Degree
"""


def _calcular(texto, hoje=HOJE):
    return CalculadorDeAnosDeExperiencia().calcular(texto, hoje)


class TestCalculadorDeAnosDeExperiencia:
    def test_soma_so_os_cargos_de_desenvolvimento_do_curriculo_real(self):
        anos = _calcular(CURRICULO_DO_AUTOR)

        assert anos.calculavel is True
        assert anos.meses == 71
        assert anos.anos == 5.9

    def test_cargo_de_suporte_e_formacao_nao_contam(self):
        texto = "Dígitro Jul 2014 - Oct 2018\nTechnical Support Specialist\nEstácio Jun 2022 - Jun 2024\nAssociate Degree"

        anos = _calcular(texto)

        assert anos.meses == 0
        assert anos.calculavel is True

    def test_le_o_formato_do_perfil_com_o_cargo_na_mesma_linha(self):
        anos = _calcular("Desenvolvedor Backend — Acme (Jan 2020 - Dez 2022)")

        assert anos.meses == 35

    def test_atual_vai_ate_o_mes_de_hoje(self):
        anos = _calcular("Engenheiro de Software, Acme: Mar 2026 - Atual", hoje=date(2026, 9, 10))

        assert anos.meses == 6

    def test_le_o_formato_mes_barra_ano(self):
        anos = _calcular("Software Developer - Acme (01/2020 - 07/2021)")

        assert anos.meses == 18

    def test_periodo_so_com_anos_vai_de_janeiro_a_dezembro(self):
        anos = _calcular("Software Engineer - Acme (2019 - 2021)")

        assert anos.meses == 35

    def test_periodos_que_se_sobrepoem_contam_uma_vez(self):
        texto = "Software Engineer - A (Jan 2020 - Dec 2021)\nSoftware Developer - B (Jun 2021 - Dec 2022)"

        anos = _calcular(texto)

        assert anos.meses == 35

    def test_o_fim_nunca_passa_de_hoje(self):
        anos = _calcular("Software Engineer - Acme (Jan 2026 - Dec 2028)", hoje=date(2026, 4, 15))

        assert anos.meses == 3

    def test_texto_sem_periodos_nao_permite_calcular(self):
        anos = _calcular("Java, Spring Boot e PostgreSQL")

        assert anos.calculavel is False
        assert anos.meses == 0

    def test_texto_vazio_nao_permite_calcular(self):
        assert _calcular("").calculavel is False

    def test_ignora_intervalo_com_mes_invalido(self):
        anos = _calcular("Software Engineer - Acme (Xyz 2020 - Dec 2021)")

        assert anos.calculavel is False

    @pytest.mark.parametrize(
        "cargo",
        ["Backend Developer", "Engenheiro de Software", "Programador", "Full Stack Engineer", "Desenvolvedora"],
    )
    def test_reconhece_cargos_de_desenvolvimento_em_portugues_e_ingles(self, cargo):
        anos = _calcular(f"Acme Jan 2020 - Dec 2020\n{cargo}")

        assert anos.meses == 11

    def test_cargo_com_desenvolvimento_e_suporte_nao_conta(self):
        anos = _calcular("Acme Jan 2020 - Dec 2020\nSoftware Engineer and Technical Support")

        assert anos.meses == 0

    def test_formata_anos_e_meses_para_exibicao(self):
        assert _calcular(CURRICULO_DO_AUTOR).formatado() == "5 anos e 11 meses"
        assert _calcular("Software Engineer - A (Jan 2020 - Jan 2021)").formatado() == "1 ano"
        assert _calcular("Software Engineer - A (Jan 2020 - Mar 2020)").formatado() == "2 meses"
