from dataclasses import replace

from jobsync.entrypoints.api.curriculo_pre_montado import PerfilDeOrigemDoPerfilEstruturado
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr
from jobsync.perfil_estruturado.domain.perfil_estruturado import (
    Conquista,
    ExperienciaProfissional,
    Idioma,
    NivelIdioma,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
    TipoExperiencia,
)
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository


class RepositorioFake(PerfilEstruturadoRepository):
    def __init__(self, perfil: PerfilEstruturado | None) -> None:
        self.perfil = perfil
        self.consultas: list[str] = []

    def salvar(self, perfil):
        raise NotImplementedError

    def buscar_por_perfil(self, perfil_identificador: str):
        self.consultas.append(perfil_identificador)
        return self.perfil


def _perfil() -> PerfilEstruturado:
    return PerfilEstruturado(
        perfil_identificador="perfil-1",
        nome_completo="Maria Silva",
        email="maria@exemplo.com",
        linkedin="linkedin.com/in/maria",
        resumo_profissional="Desenvolvedora backend.",
        experiencias=(
            ExperienciaProfissional(
                empresa="Acme",
                cargo="Dev Python",
                periodo="2020 - 2022",
                descricao="",
                conquistas=(Conquista("Reduzi a latência em 40%"),),
                contexto="Plataforma de pagamentos",
                responsabilidades=("Manter APIs",),
                skills=(Skill("Python", OrigemSkill.INFORMADA),),
            ),
        ),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=("Python", "SQL"),
    )


class TestPerfilDeOrigemDoPerfilEstruturado:
    def test_perfil_inexistente_devolve_none(self):
        origem = PerfilDeOrigemDoPerfilEstruturado(RepositorioFake(None))

        assert origem.buscar("perfil-1") is None

    def test_busca_pelo_identificador_informado(self):
        repositorio = RepositorioFake(_perfil())

        PerfilDeOrigemDoPerfilEstruturado(repositorio).buscar("perfil-42")

        assert repositorio.consultas == ["perfil-42"]

    def test_traz_nome_email_e_linkedin_como_termos_pessoais(self):
        origem = PerfilDeOrigemDoPerfilEstruturado(RepositorioFake(_perfil())).buscar("perfil-1")

        assert origem.termos_pessoais == ("Maria Silva", "maria@exemplo.com", "linkedin.com/in/maria")

    def test_traz_resumo_tecnologias_e_experiencias_com_os_blocos(self):
        origem = PerfilDeOrigemDoPerfilEstruturado(RepositorioFake(_perfil())).buscar("perfil-1")

        assert origem.resumo_profissional == "Desenvolvedora backend."
        assert origem.tecnologias == ("Python", "SQL")
        experiencia = origem.experiencias[0]
        assert (experiencia.cargo, experiencia.empresa, experiencia.periodo) == ("Dev Python", "Acme", "2020 - 2022")
        assert experiencia.conquistas == ("Reduzi a latência em 40%",)
        assert experiencia.responsabilidades == ("Manter APIs",)
        assert experiencia.skills == ("Python",)
        assert experiencia.contexto == "Plataforma de pagamentos"

    def test_perfil_sem_experiencias_devolve_origem_sem_experiencias(self):
        perfil = PerfilEstruturado(
            perfil_identificador="perfil-1",
            nome_completo="Maria Silva",
            email="maria@exemplo.com",
            linkedin="",
            resumo_profissional="",
            experiencias=(),
            formacoes=(),
            certificacoes=(),
            idiomas=(),
            tecnologias=("Go",),
        )

        origem = PerfilDeOrigemDoPerfilEstruturado(RepositorioFake(perfil)).buscar("perfil-1")

        assert origem.experiencias == ()
        assert origem.termos_pessoais == ("Maria Silva", "maria@exemplo.com")


class TestQualidadeDoCurriculoNoPerfilDeOrigem:
    def test_traz_os_idiomas_com_o_nivel_cefr_informado_e_sem_conversao(self):
        perfil = replace(
            _perfil(),
            idiomas=(
                Idioma("Inglês", NivelIdioma.INTERMEDIARIO, NivelCefr.B1),
                Idioma("Espanhol", NivelIdioma.BASICO),
            ),
        )

        origem = PerfilDeOrigemDoPerfilEstruturado(RepositorioFake(perfil)).buscar("perfil-1")

        assert [(i.idioma, i.nivel, i.nivel_cefr) for i in origem.idiomas] == [
            ("Inglês", "Intermediário", NivelCefr.B1),
            ("Espanhol", "Básico", None),
        ]

    def test_traz_o_tipo_da_experiencia_e_as_skills_que_o_usuario_informou(self):
        base = _perfil()
        experiencia = replace(
            base.experiencias[0],
            tipo=TipoExperiencia.PROJETO_PESSOAL,
            skills=(Skill("Python", OrigemSkill.INFORMADA), Skill("Kafka", OrigemSkill.ADICIONADA_ATS)),
        )

        origem = PerfilDeOrigemDoPerfilEstruturado(RepositorioFake(replace(base, experiencias=(experiencia,)))).buscar(
            "perfil-1"
        )

        assert origem.experiencias[0].projeto_pessoal is True
        assert origem.experiencias[0].skills == ("Python", "Kafka")
        assert origem.experiencias[0].skills_informadas == ("Python",)
