import pytest

from jobsync.perfil_estruturado import (
    ExperienciaProfissional,
    Idioma,
    NivelIdioma,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
    TipoExperiencia,
)
from jobsync.shared_kernel.domain.contato import ContatoDoCandidato
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr


def _experiencia(**sobrescritas) -> ExperienciaProfissional:
    dados = dict(empresa="Starian", cargo="Dev", periodo="2024 - Atual", descricao="")
    dados.update(sobrescritas)
    return ExperienciaProfissional(**dados)


def _perfil(**sobrescritas) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="matheus",
        nome_completo="Matheus Moreira",
        email="matheus@example.com",
        linkedin="",
        resumo_profissional="",
        experiencias=(),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=(),
    )
    dados.update(sobrescritas)
    return PerfilEstruturado(**dados)


class TestSkill:
    def test_guarda_o_nome_sem_espacos_nas_pontas_e_a_origem(self):
        skill = Skill("  Java ", OrigemSkill.INFORMADA)

        assert skill.nome == "Java"
        assert skill.origem is OrigemSkill.INFORMADA

    def test_nome_vazio_levanta_erro(self):
        with pytest.raises(ValueError, match="skill"):
            Skill("  ", OrigemSkill.INFORMADA)

    def test_a_origem_e_obrigatoria(self):
        with pytest.raises(TypeError):
            Skill("Java")

    def test_as_tres_origens_existem(self):
        assert {origem.name for origem in OrigemSkill} == {"INFORMADA", "EXTRAIDA", "ADICIONADA_ATS"}


class TestSkillsDaExperiencia:
    def test_as_skills_guardam_a_origem_de_cada_uma(self):
        experiencia = _experiencia(
            skills=(Skill("Java", OrigemSkill.INFORMADA), Skill("Kafka", OrigemSkill.ADICIONADA_ATS))
        )

        assert [(s.nome, s.origem) for s in experiencia.skills] == [
            ("Java", OrigemSkill.INFORMADA),
            ("Kafka", OrigemSkill.ADICIONADA_ATS),
        ]

    def test_nomes_das_skills_devolve_so_os_nomes_na_ordem(self):
        experiencia = _experiencia(
            skills=(Skill("Java", OrigemSkill.INFORMADA), Skill("Kafka", OrigemSkill.EXTRAIDA))
        )

        assert experiencia.nomes_das_skills == ("Java", "Kafka")

    @pytest.mark.parametrize(
        ("um", "outro"),
        [("Java", "java"), ("Postgres", "PostgreSQL"), ("Apache Kafka", "Kafka"), ("React.js", "ReactJS")],
    )
    def test_skills_com_a_mesma_forma_canonica_levantam_erro(self, um, outro):
        with pytest.raises(ValueError, match="duplicadas"):
            _experiencia(skills=(Skill(um, OrigemSkill.INFORMADA), Skill(outro, OrigemSkill.EXTRAIDA)))

    def test_skills_c_c_sustenido_e_c_mais_mais_continuam_distintas(self):
        experiencia = _experiencia(
            skills=tuple(Skill(nome, OrigemSkill.INFORMADA) for nome in ("C", "C#", "C++"))
        )

        assert experiencia.nomes_das_skills == ("C", "C#", "C++")


class TestTipoEProdutosDaExperiencia:
    def test_o_tipo_padrao_e_emprego_e_nao_ha_produtos(self):
        experiencia = _experiencia()

        assert experiencia.tipo is TipoExperiencia.EMPREGO
        assert experiencia.produtos == ()

    def test_tipo_projeto_pessoal(self):
        assert _experiencia(tipo=TipoExperiencia.PROJETO_PESSOAL).tipo is TipoExperiencia.PROJETO_PESSOAL

    def test_produtos_perdem_os_espacos_das_pontas(self):
        assert _experiencia(produtos=(" Portal do Cliente ",)).produtos == ("Portal do Cliente",)

    def test_produto_vazio_levanta_erro(self):
        with pytest.raises(ValueError, match="produto"):
            _experiencia(produtos=("Portal", "  "))

    def test_produtos_nao_contam_como_bloco_e_a_experiencia_segue_legada(self):
        assert _experiencia(descricao="Backend.", produtos=("Portal",)).eh_legada is True


class TestTituloEContatoDoPerfil:
    def test_titulo_e_contato_comecam_vazios(self):
        perfil = _perfil()

        assert perfil.titulo_profissional == ""
        assert perfil.contato == ContatoDoCandidato()

    def test_guarda_o_titulo_e_o_contato(self):
        contato = ContatoDoCandidato(telefone="+55 11 99999-0000", cidade="São Paulo", uf="SP")

        perfil = _perfil(titulo_profissional="Engenheiro de Software Backend", contato=contato)

        assert perfil.titulo_profissional == "Engenheiro de Software Backend"
        assert perfil.contato == contato


class TestIdiomaComNivelCefr:
    def test_o_nivel_cefr_e_opcional(self):
        assert Idioma("Inglês", NivelIdioma.INTERMEDIARIO).nivel_cefr is None

    def test_guarda_o_nivel_cefr_sem_converter_o_nivel_antigo(self):
        idioma = Idioma("Inglês", NivelIdioma.INTERMEDIARIO, NivelCefr.B2)

        assert idioma.nivel is NivelIdioma.INTERMEDIARIO
        assert idioma.nivel_cefr is NivelCefr.B2


class TestSkillNaExperienciaComOrigem:
    def test_acrescenta_a_skill_com_a_origem_informada(self):
        perfil = _perfil(experiencias=(_experiencia(skills=(Skill("Java", OrigemSkill.INFORMADA),)),))

        atualizado = perfil.com_skill_na_experiencia(0, "Kafka", OrigemSkill.ADICIONADA_ATS)

        assert atualizado.experiencias[0].skills == (
            Skill("Java", OrigemSkill.INFORMADA),
            Skill("Kafka", OrigemSkill.ADICIONADA_ATS),
        )

    def test_sinonimo_de_uma_skill_existente_nao_se_repete_nem_muda_a_origem(self):
        perfil = _perfil(experiencias=(_experiencia(skills=(Skill("PostgreSQL", OrigemSkill.INFORMADA),)),))

        atualizado = perfil.com_skill_na_experiencia(0, "Postgres", OrigemSkill.ADICIONADA_ATS)

        assert atualizado.experiencias[0].skills == (Skill("PostgreSQL", OrigemSkill.INFORMADA),)


class TestSincroniaDeSkillsComAForma:
    def test_skill_sinonimo_de_uma_tecnologia_geral_nao_e_ausente(self):
        perfil = _perfil(
            experiencias=(_experiencia(skills=(Skill("Postgres", OrigemSkill.EXTRAIDA), Skill("Flyway", OrigemSkill.EXTRAIDA))),),
            tecnologias=("PostgreSQL",),
        )

        assert perfil.tecnologias_ausentes() == ("Flyway",)

    def test_com_tecnologias_das_experiencias_inclui_o_nome_da_skill(self):
        perfil = _perfil(
            experiencias=(_experiencia(skills=(Skill("Flyway", OrigemSkill.EXTRAIDA),)),), tecnologias=("Java",)
        )

        assert perfil.com_tecnologias_das_experiencias().tecnologias == ("Java", "Flyway")
