"""Testes do domínio de práticas da vaga sustentadas por uma experiência."""
from jobsync.curriculo.domain.praticas_da_vaga import praticas_sustentadas

VAGA_COM_IA = (
    "Requirements:\n- 5+ years with Python\n"
    "- Daily use of AI coding tools in your development workflow.\n"
)


class TestPraticasSustentadas:
    def test_vaga_pede_uso_de_ia_e_experiencia_cita_ferramentas_devolve_a_pratica_com_as_ferramentas(self):
        praticas = praticas_sustentadas(
            VAGA_COM_IA, "Desenvolvi APIs com apoio do GitHub Copilot e do Cursor."
        )

        assert len(praticas) == 1
        assert praticas[0].ferramentas == ("GitHub Copilot", "Cursor")
        assert "ferramentas de ia" in praticas[0].descricao.lower()

    def test_vaga_em_portugues_tambem_e_detectada(self):
        praticas = praticas_sustentadas(
            "Uso diário de ferramentas de IA para programar.", "Usei ChatGPT para acelerar entregas."
        )

        assert [p.ferramentas for p in praticas] == [("ChatGPT",)]

    def test_experiencia_sem_ferramenta_de_ia_nao_gera_pratica(self):
        assert praticas_sustentadas(VAGA_COM_IA, "Desenvolvi APIs em Python.") == ()

    def test_vaga_sem_pedido_de_ia_nao_gera_pratica_mesmo_com_ferramenta_na_experiencia(self):
        assert praticas_sustentadas("Vaga Java sênior.", "Usei GitHub Copilot.") == ()

    def test_ferramenta_e_palavra_inteira(self):
        assert praticas_sustentadas(VAGA_COM_IA, "Trabalhei com o cursor do banco de dados Oracle.") == ()

    def test_nao_repete_a_ferramenta_citada_mais_de_uma_vez(self):
        praticas = praticas_sustentadas(VAGA_COM_IA, "Copilot no dia a dia. GitHub Copilot em revisões.")

        assert praticas[0].ferramentas == ("GitHub Copilot",)
