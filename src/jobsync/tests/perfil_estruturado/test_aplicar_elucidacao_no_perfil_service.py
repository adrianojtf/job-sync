"""Testes do caso de uso AplicarElucidacaoNoPerfil (JOB-0049)."""
import pytest

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.perfil_estruturado import (
    ExperienciaProfissional,
    OrigemConquista,
    OrigemSkill,
    PerfilEstruturado,
    Skill,
)
from jobsync.perfil_estruturado.adapters.perfil_estruturado_repository_fake import (
    PerfilEstruturadoRepositoryFake,
)
from jobsync.perfil_estruturado.domain.exceptions import ExperienciaNaoEncontrada, PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.domain.perfil_estruturado import Conquista
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil import (
    AplicarElucidacaoNoPerfil,
    AplicarElucidacaoNoPerfilInputDto,
    ItemParaOPerfil,
)


def _perfil(**overrides) -> PerfilEstruturado:
    dados = dict(
        perfil_identificador="adriano",
        nome_completo="Adriano Teixeira",
        email="adriano@email.com",
        linkedin="",
        resumo_profissional="Backend.",
        experiencias=(
            ExperienciaProfissional("Neoway", "Dev Java", "2020", "APIs."),
            ExperienciaProfissional(
                "TechCorp",
                "Engenheiro",
                "2022",
                "",
                conquistas=(Conquista("Reduzi o tempo de deploy em 30%."),),
                skills=(Skill("Java", OrigemSkill.INFORMADA),),
            ),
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


def _entrada(*itens: ItemParaOPerfil, indice: int = 1, perfil: str = "adriano") -> AplicarElucidacaoNoPerfilInputDto:
    return AplicarElucidacaoNoPerfilInputDto(perfil_identificador=perfil, experiencia_indice=indice, itens=itens)


def _executar(repositorio, *itens, **kwargs) -> PerfilEstruturado:
    return AplicarElucidacaoNoPerfil(repositorio).executar(_entrada(*itens, **kwargs))


class TestAplicarElucidacaoNoPerfil:
    def test_skill_gravada_pela_elucidacao_guiada_por_ats_guarda_essa_origem(self, repositorio):
        perfil = _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"))

        assert perfil.experiencias[1].skills[-1] == Skill("Kafka", OrigemSkill.ADICIONADA_ATS)

    def test_grava_cada_item_no_campo_do_seu_destino(self, repositorio):
        perfil = _executar(
            repositorio,
            ItemParaOPerfil(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka em eventos."),
            ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"),
            ItemParaOPerfil(DestinoDoConteudo.CONTEXTO, "Plataforma de pagamentos."),
            ItemParaOPerfil(DestinoDoConteudo.CONQUISTA, "Reduzi a latência em 30%."),
        )

        experiencia = perfil.experiencias[1]
        assert experiencia.responsabilidades == ("Usei Kafka em eventos.",)
        assert experiencia.nomes_das_skills == ("Java", "Kafka")
        assert experiencia.contexto == "Plataforma de pagamentos."
        assert [c.texto for c in experiencia.conquistas] == [
            "Reduzi o tempo de deploy em 30%.",
            "Reduzi a latência em 30%.",
        ]

    def test_conquista_entra_com_origem_de_elucidacao_guiada_por_ats(self, repositorio):
        perfil = _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.CONQUISTA, "Reduzi a latência em 30%."))

        assert perfil.experiencias[1].conquistas[-1].origem is OrigemConquista.ELUCIDACAO_ATS

    def test_persiste_o_perfil_atualizado_sem_mexer_nas_outras_experiencias(self, repositorio):
        _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"))

        salvo = repositorio.buscar_por_perfil("adriano")
        assert salvo.experiencias[1].nomes_das_skills == ("Java", "Kafka")
        assert salvo.experiencias[0] == _perfil().experiencias[0]

    def test_conquista_parecida_com_uma_guardada_e_ignorada(self, repositorio):
        perfil = _executar(
            repositorio, ItemParaOPerfil(DestinoDoConteudo.CONQUISTA, "Reduzi o tempo de deploy em 30%")
        )

        assert len(perfil.experiencias[1].conquistas) == 1

    def test_com_a_gravacao_desligada_nao_altera_o_perfil(self, repositorio):
        repositorio.salvar(_perfil(gravar_elucidacoes_no_perfil=False))

        perfil = _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"))

        assert perfil.experiencias[1].nomes_das_skills == ("Java",)
        assert repositorio.buscar_por_perfil("adriano").experiencias[1].nomes_das_skills == ("Java",)

    def test_perfil_inexistente_levanta_erro(self, repositorio):
        with pytest.raises(PerfilEstruturadoNaoEncontrado):
            _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"), perfil="outro")

    @pytest.mark.parametrize("indice", [-1, 2, 9])
    def test_experiencia_inexistente_levanta_erro(self, repositorio, indice):
        with pytest.raises(ExperienciaNaoEncontrada):
            _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"), indice=indice)

    def test_sem_itens_levanta_erro(self, repositorio):
        with pytest.raises(ValueError, match="item"):
            _executar(repositorio)

    def test_item_com_texto_vazio_levanta_erro_e_nada_e_gravado(self, repositorio):
        with pytest.raises(ValueError):
            _executar(
                repositorio,
                ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"),
                ItemParaOPerfil(DestinoDoConteudo.RESPONSABILIDADE, "   "),
            )

        assert repositorio.buscar_por_perfil("adriano").experiencias[1].nomes_das_skills == ("Java",)


class TestEdicaoDeItemExistente:
    @pytest.fixture
    def repositorio(self) -> PerfilEstruturadoRepositoryFake:
        repositorio = PerfilEstruturadoRepositoryFake()
        experiencias = (
            _perfil().experiencias[0],
            ExperienciaProfissional(
                "TechCorp",
                "Engenheiro",
                "2022",
                "",
                responsabilidades=("Manter APIs.", "Fazer code review."),
                conquistas=(Conquista("Reduzi o tempo de deploy em 30%."),),
                skills=(Skill("Java", OrigemSkill.INFORMADA),),
            ),
        )
        repositorio.salvar(_perfil(experiencias=experiencias))
        return repositorio

    def test_responsabilidade_editada_troca_a_original_na_mesma_posicao(self, repositorio):
        item = ItemParaOPerfil(DestinoDoConteudo.RESPONSABILIDADE, "Mantive APIs com Kafka.", "Manter APIs.")

        perfil = _executar(repositorio, item)

        assert perfil.experiencias[1].responsabilidades == ("Mantive APIs com Kafka.", "Fazer code review.")

    def test_conquista_editada_troca_a_original_e_vira_de_elucidacao(self, repositorio):
        item = ItemParaOPerfil(
            DestinoDoConteudo.CONQUISTA, "Reduzi o tempo de deploy em 30% com pipelines.", "Reduzi o tempo de deploy em 30%."
        )

        perfil = _executar(repositorio, item)

        conquistas = perfil.experiencias[1].conquistas
        assert conquistas == (
            Conquista("Reduzi o tempo de deploy em 30% com pipelines.", OrigemConquista.ELUCIDACAO_ATS),
        )

    def test_item_a_substituir_que_nao_existe_mais_e_adicionado(self, repositorio):
        item = ItemParaOPerfil(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka.", "Responsabilidade removida.")

        perfil = _executar(repositorio, item)

        assert perfil.experiencias[1].responsabilidades == ("Manter APIs.", "Fazer code review.", "Usei Kafka.")

    def test_item_sem_substituicao_continua_sendo_adicionado(self, repositorio):
        perfil = _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka."))

        assert perfil.experiencias[1].responsabilidades[-1] == "Usei Kafka."
        assert len(perfil.experiencias[1].responsabilidades) == 3


class TestTecnologiasGerais:
    def test_skill_nova_tambem_entra_nas_tecnologias_gerais_do_perfil(self, repositorio):
        perfil = _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"))

        assert perfil.tecnologias == ("Java", "Kafka")
        assert repositorio.buscar_por_perfil("adriano").tecnologias == ("Java", "Kafka")

    def test_sem_skill_nova_as_tecnologias_nao_mudam(self, repositorio):
        perfil = _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka."))

        assert perfil.tecnologias == ("Java",)

    def test_com_a_gravacao_desligada_as_tecnologias_nao_mudam(self, repositorio):
        repositorio.salvar(_perfil(gravar_elucidacoes_no_perfil=False))

        _executar(repositorio, ItemParaOPerfil(DestinoDoConteudo.SKILL, "Kafka"))

        assert repositorio.buscar_por_perfil("adriano").tecnologias == ("Java",)
