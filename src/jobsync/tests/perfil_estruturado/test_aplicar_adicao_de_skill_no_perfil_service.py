"""Testes do caso de uso AplicarAdicaoDeSkillNoPerfil (JOB-0050)."""
import pytest

from jobsync.perfil_estruturado import ExperienciaProfissional, OrigemSkill, PerfilEstruturado, Skill
from jobsync.perfil_estruturado.adapters.perfil_estruturado_repository_fake import (
    PerfilEstruturadoRepositoryFake,
)
from jobsync.perfil_estruturado.domain.exceptions import ExperienciaNaoEncontrada, PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.service_layer.aplicar_adicao_de_skill_no_perfil import (
    AplicarAdicaoDeSkillNoPerfil,
    AplicarAdicaoDeSkillNoPerfilInputDto,
    SubstituicaoDeResponsabilidade,
)


def _perfil(**overrides) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="adriano",
        nome_completo="Adriano Teixeira",
        email="adriano@email.com",
        linkedin="",
        resumo_profissional="Backend.",
        experiencias=(
            ExperienciaProfissional("Neoway", "Dev Java", "2020", "", responsabilidades=("Manter APIs.",), skills=(Skill("Java", OrigemSkill.INFORMADA),)),
            ExperienciaProfissional("TechCorp", "Engenheiro", "2022", "", responsabilidades=("Revisar código.",)),
        ),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=("Java",),
    )
    dados.update(overrides)
    return PerfilEstruturado(**dados)


@pytest.fixture
def repositorio() -> PerfilEstruturadoRepositoryFake:
    repositorio = PerfilEstruturadoRepositoryFake()
    repositorio.salvar(_perfil())
    return repositorio


def _executar(repositorio, *substituicoes, skill="Redis", indice=0, perfil="adriano"):
    entrada = AplicarAdicaoDeSkillNoPerfilInputDto(
        perfil_identificador=perfil, experiencia_indice=indice, skill=skill, substituicoes=substituicoes
    )
    return AplicarAdicaoDeSkillNoPerfil(repositorio).executar(entrada)


class TestAplicarAdicaoDeSkillNoPerfil:
    def test_a_skill_adicionada_pelo_ats_guarda_essa_origem(self, repositorio):
        resultado = _executar(repositorio)

        assert resultado.perfil.experiencias[0].skills[-1] == Skill("Redis", OrigemSkill.ADICIONADA_ATS)

    def test_adiciona_a_skill_na_experiencia_e_nas_tecnologias_gerais(self, repositorio):
        resultado = _executar(repositorio)

        assert resultado.perfil.experiencias[0].nomes_das_skills == ("Java", "Redis")
        assert resultado.perfil.tecnologias == ("Java", "Redis")
        assert repositorio.buscar_por_perfil("adriano").tecnologias == ("Java", "Redis")

    def test_substitui_a_responsabilidade_aceita(self, repositorio):
        resultado = _executar(repositorio, SubstituicaoDeResponsabilidade("Manter APIs.", "Manter APIs com Redis."))

        assert resultado.perfil.experiencias[0].responsabilidades == ("Manter APIs com Redis.",)
        assert resultado.substituicoes_nao_encontradas == ()

    def test_original_inexistente_grava_so_a_skill_e_informa(self, repositorio):
        resultado = _executar(
            repositorio, SubstituicaoDeResponsabilidade("Texto que mudou.", "Texto que mudou com Redis.")
        )

        assert resultado.perfil.experiencias[0].nomes_das_skills == ("Java", "Redis")
        assert resultado.perfil.experiencias[0].responsabilidades == ("Manter APIs.",)
        assert resultado.substituicoes_nao_encontradas == ("Texto que mudou.",)

    def test_skill_ja_presente_nao_se_repete(self, repositorio):
        resultado = _executar(repositorio, skill="java")

        assert resultado.perfil.experiencias[0].nomes_das_skills == ("Java",)

    def test_nao_mexe_nas_outras_experiencias(self, repositorio):
        resultado = _executar(repositorio)

        assert resultado.perfil.experiencias[1] == _perfil().experiencias[1]

    def test_com_a_gravacao_desligada_devolve_o_perfil_sem_mudanca(self, repositorio):
        repositorio.salvar(_perfil(gravar_elucidacoes_no_perfil=False))

        resultado = _executar(repositorio, SubstituicaoDeResponsabilidade("Manter APIs.", "Manter APIs com Redis."))

        assert resultado.perfil.experiencias[0].nomes_das_skills == ("Java",)
        assert repositorio.buscar_por_perfil("adriano").experiencias[0].responsabilidades == ("Manter APIs.",)

    @pytest.mark.parametrize(
        "nova",
        ["Manter APIs.", "Manter APIs para 500 clientes com Redis.", "Mantive com Redis.", "Manter APIs de pagamento."],
    )
    def test_reescrita_que_nao_so_acrescenta_a_skill_levanta_erro_e_nada_e_gravado(self, repositorio, nova):
        with pytest.raises(ValueError, match="acrescentar"):
            _executar(repositorio, SubstituicaoDeResponsabilidade("Manter APIs.", nova))

        assert repositorio.buscar_por_perfil("adriano").experiencias[0].nomes_das_skills == ("Java",)

    @pytest.mark.parametrize("skill", ["", "  "])
    def test_skill_vazia_levanta_erro(self, repositorio, skill):
        with pytest.raises(ValueError, match="skill"):
            _executar(repositorio, skill=skill)

    def test_perfil_inexistente_levanta_erro(self, repositorio):
        with pytest.raises(PerfilEstruturadoNaoEncontrado):
            _executar(repositorio, perfil="outro")

    @pytest.mark.parametrize("indice", [-1, 2, 9])
    def test_experiencia_inexistente_levanta_erro(self, repositorio, indice):
        with pytest.raises(ExperienciaNaoEncontrada):
            _executar(repositorio, indice=indice)
