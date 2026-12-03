from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem


def _perfil(**campos) -> PerfilDeOrigem:
    base = {
        "termos_pessoais": ("Maria Silva", "maria@exemplo.com"),
        "resumo_profissional": "Desenvolvedora backend com foco em dados.",
        "experiencias": (
            ExperienciaParaAvaliacao(
                descricao="Plataforma de pagamentos",
                cargo="Dev Python",
                empresa="Acme",
                periodo="2020 - 2022",
                conquistas=("Reduzi a latência em 40%",),
            ),
        ),
        "tecnologias": ("Python", "SQL"),
    }
    return PerfilDeOrigem(**{**base, **campos})


class TestPerfilDeOrigem:
    def test_o_texto_base_reune_resumo_experiencias_e_tecnologias(self):
        texto = _perfil().texto_base

        assert "Desenvolvedora backend com foco em dados." in texto
        assert "Dev Python - Acme (2020 - 2022)" in texto
        assert "Plataforma de pagamentos" in texto
        assert "Reduzi a latência em 40%" in texto
        assert "Tecnologias: Python, SQL" in texto

    def test_o_texto_base_nao_traz_o_nome_nem_o_contato_do_candidato(self):
        texto = _perfil().texto_base

        assert "Maria" not in texto
        assert "maria@exemplo.com" not in texto

    def test_periodo_em_branco_nao_deixa_parenteses_vazios(self):
        experiencia = ExperienciaParaAvaliacao(descricao="Texto", cargo="Dev", empresa="Acme", periodo="")

        texto = _perfil(experiencias=(experiencia,)).texto_base

        assert "Dev - Acme\n" in texto
        assert "()" not in texto

    def test_sem_conteudo_o_texto_base_fica_vazio(self):
        perfil = _perfil(resumo_profissional="  ", experiencias=(), tecnologias=())

        assert perfil.texto_base == ""

    def test_so_com_tecnologias_ja_ha_base(self):
        perfil = _perfil(resumo_profissional="", experiencias=(), tecnologias=("Go",))

        assert perfil.texto_base == "Tecnologias: Go"

    def test_a_lista_de_experiencias_vira_tupla(self):
        experiencia = ExperienciaParaAvaliacao(descricao="Texto", cargo="Dev", empresa="Acme", periodo="2021")

        perfil = _perfil(experiencias=[experiencia])

        assert perfil.experiencias == (experiencia,)
