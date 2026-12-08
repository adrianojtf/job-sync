"""Testes do caso de uso AplicarCompletudeNoPerfil: produtos, framework e versão confirmados (JOB-0053)."""
import pytest

from jobsync.curriculo.domain.completude_do_perfil import TipoDePerguntaDeCompletude
from jobsync.perfil_estruturado import ExperienciaProfissional, OrigemSkill, PerfilEstruturado, Skill
from jobsync.perfil_estruturado.adapters.perfil_estruturado_repository_fake import (
    PerfilEstruturadoRepositoryFake,
)
from jobsync.perfil_estruturado.domain.exceptions import PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil import (
    AplicarCompletudeNoPerfil,
    AplicarCompletudeNoPerfilInputDto,
    RespostaDeCompletude,
)


def _perfil(**overrides) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="adriano",
        nome_completo="Adriano Teixeira",
        email="adriano@email.com",
        linkedin="",
        resumo_profissional="Backend.",
        experiencias=(
            ExperienciaProfissional(
                "Acme", "Dev", "2023 - Atual", "", skills=(Skill("Java", OrigemSkill.INFORMADA),)
            ),
            ExperienciaProfissional("Beta", "Dev", "2020 - 2022", ""),
        ),
        formacoes=(),
        certificacoes=(),
        idiomas=(),
        tecnologias=("Java",),
        gravar_elucidacoes_no_perfil=True,
    )
    dados.update(overrides)
    return PerfilEstruturado(**dados)


@pytest.fixture
def repositorio() -> PerfilEstruturadoRepositoryFake:
    repositorio = PerfilEstruturadoRepositoryFake()
    repositorio.salvar(_perfil())
    return repositorio


def _executar(repositorio, *respostas, confirmado=True, perfil="adriano") -> PerfilEstruturado:
    entrada = AplicarCompletudeNoPerfilInputDto(perfil, tuple(respostas), confirmado)
    return AplicarCompletudeNoPerfil(repositorio).executar(entrada)


class TestAplicarCompletudeNoPerfil:
    def test_produtos_gravados_na_experiencia_sem_repeticao(self, repositorio):
        perfil = _executar(
            repositorio,
            RespostaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, 1, "Portal do Cliente, Portal do Cliente, App Beta"),
        )

        assert perfil.experiencias[1].produtos == ("Portal do Cliente", "App Beta")

    def test_framework_do_cargo_entra_como_skill_informada(self, repositorio):
        perfil = _executar(repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO, 0, "Spring"))

        assert perfil.experiencias[0].skills[-1] == Skill("Spring", OrigemSkill.INFORMADA)

    def test_versao_troca_a_skill_pela_versao_informada_na_mesma_posicao(self, repositorio):
        perfil = _executar(
            repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA, 0, "17", "Java")
        )

        assert perfil.experiencias[0].skills == (Skill("Java 17", OrigemSkill.INFORMADA),)

    def test_versao_de_tecnologia_ausente_da_experiencia_levanta_erro(self, repositorio):
        with pytest.raises(ValueError):
            _executar(repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA, 0, "17", "Kafka"))

    def test_sem_confirmacao_nada_e_gravado(self, repositorio):
        with pytest.raises(ValueError):
            _executar(
                repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, 1, "Portal"), confirmado=False
            )

        assert repositorio.buscar_por_perfil("adriano").experiencias[1].produtos == ()

    def test_resposta_em_branco_levanta_erro(self, repositorio):
        with pytest.raises(ValueError):
            _executar(repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, 1, "   "))

    def test_com_a_gravacao_desligada_o_perfil_volta_sem_mudanca(self, repositorio):
        repositorio.salvar(_perfil(gravar_elucidacoes_no_perfil=False))

        perfil = _executar(repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, 1, "Portal"))

        assert perfil.experiencias[1].produtos == ()

    def test_perfil_inexistente_levanta_erro(self, repositorio):
        with pytest.raises(PerfilEstruturadoNaoEncontrado):
            _executar(
                repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, 1, "Portal"), perfil="outro"
            )

    def test_a_skill_nova_entra_nas_tecnologias_gerais(self, repositorio):
        perfil = _executar(repositorio, RespostaDeCompletude(TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO, 0, "Spring"))

        assert "Spring" in perfil.tecnologias
