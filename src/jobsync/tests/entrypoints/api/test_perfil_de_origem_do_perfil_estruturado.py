from jobsync.entrypoints.api.curriculo_pre_montado import PerfilDeOrigemDoPerfilEstruturado
from jobsync.perfil_estruturado.domain.perfil_estruturado import (
    Conquista,
    ExperienciaProfissional,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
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
