from dataclasses import replace

from jobsync.entrypoints.api.curriculo_pre_montado import experiencias_do_perfil, resolver_fonte_do_curriculo
from jobsync.perfil_estruturado import Conquista, ExperienciaProfissional, OrigemSkill, PerfilEstruturado, Skill


def _perfil(*experiencias: ExperienciaProfissional) -> PerfilEstruturado:
    return PerfilEstruturado(
        perfil_identificador="adriano",
        nome_completo="Adriano",
        email="adriano@email.com",
        linkedin="",
        resumo_profissional="",
        experiencias=experiencias,
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=(),
    )


class TestExperienciasDoPerfil:
    def test_leva_os_quatro_blocos_para_a_experiencia_de_avaliacao(self):
        perfil = _perfil(
            ExperienciaProfissional(
                "Starian", "Dev", "2024", "",
                conquistas=(Conquista("Atendi 1.000 usuários"),),
                contexto="ERP financeiro.",
                responsabilidades=("Projetar telas",),
                skills=(Skill("Java", OrigemSkill.INFORMADA), Skill("SQL", OrigemSkill.INFORMADA)),
            )
        )

        (experiencia,) = experiencias_do_perfil(perfil)

        assert experiencia.contexto == "ERP financeiro."
        assert experiencia.responsabilidades == ("Projetar telas",)
        assert experiencia.conquistas == ("Atendi 1.000 usuários",)
        assert experiencia.skills == ("Java", "SQL")

    def test_perfil_sem_experiencias_devolve_none(self):
        assert experiencias_do_perfil(_perfil()) is None


class TestFonteComPerfilDeOrigem:
    class _Buscar:
        def __init__(self, perfil):
            self._perfil = perfil

        def executar(self, perfil_identificador):
            return self._perfil

    def test_a_fonte_por_perfil_estruturado_traz_o_perfil_de_origem_para_a_auditoria(self):
        perfil = _perfil(
            ExperienciaProfissional(
                "Starian", "Dev", "2024", "",
                conquistas=(Conquista("Atendi 1.000 usuários"),),
                skills=(Skill("Java", OrigemSkill.INFORMADA), Skill("Kafka", OrigemSkill.EXTRAIDA)),
            )
        )
        perfil = replace(perfil, resumo_profissional="Desenvolvedor.", titulo_profissional="Engenheira de Dados")

        fonte = resolver_fonte_do_curriculo("adriano", None, None, self._Buscar(perfil), None)

        assert fonte.perfil_de_origem.resumo_profissional == "Desenvolvedor."
        assert fonte.perfil_de_origem.titulo_profissional == "Engenheira de Dados"
        assert fonte.perfil_de_origem.experiencias[0].skills_informadas == ("Java",)
