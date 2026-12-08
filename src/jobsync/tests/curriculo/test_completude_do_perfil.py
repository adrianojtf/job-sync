"""Testes das perguntas de completude do perfil: produtos, framework do cargo atual e versão (JOB-0053)."""
import pytest

from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.curriculo.domain.completude_do_perfil import (
    LIMITE_DE_PERGUNTAS_DE_PRODUTOS,
    PerguntaDeCompletude,
    TipoDePerguntaDeCompletude,
    perguntas_de_completude,
)
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import PerfilDeOrigemNaoEncontrado
from jobsync.curriculo.service_layer.gerar_perguntas_de_completude import (
    GerarPerguntasDeCompletude,
    GerarPerguntasDeCompletudeInputDto,
)
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
    VersaoExigida,
)


def _experiencia(**campos) -> ExperienciaParaAvaliacao:
    base = {"descricao": "", "cargo": "Dev", "empresa": "Acme", "periodo": "2020 - 2022"}
    return ExperienciaParaAvaliacao(**{**base, **campos})


def _do_tipo(perguntas, tipo):
    return [pergunta for pergunta in perguntas if pergunta.tipo is tipo]


class TestPerguntasDeProdutos:
    def test_experiencia_de_emprego_sem_produtos_gera_uma_pergunta_com_o_indice(self):
        experiencias = (_experiencia(produtos=("Portal",)), _experiencia(empresa="Beta"))

        perguntas = _do_tipo(perguntas_de_completude(experiencias, ()), TipoDePerguntaDeCompletude.PRODUTOS)

        assert [(pergunta.experiencia_indice, "Beta" in pergunta.texto) for pergunta in perguntas] == [(1, True)]

    def test_projeto_pessoal_nao_gera_pergunta_de_produtos(self):
        experiencias = (_experiencia(projeto_pessoal=True),)

        perguntas = perguntas_de_completude(experiencias, ())

        assert _do_tipo(perguntas, TipoDePerguntaDeCompletude.PRODUTOS) == []

    def test_limita_as_perguntas_de_produtos_as_primeiras_experiencias(self):
        experiencias = tuple(_experiencia(empresa=f"Empresa {i}") for i in range(LIMITE_DE_PERGUNTAS_DE_PRODUTOS + 2))

        perguntas = _do_tipo(perguntas_de_completude(experiencias, ()), TipoDePerguntaDeCompletude.PRODUTOS)

        assert [pergunta.experiencia_indice for pergunta in perguntas] == list(range(LIMITE_DE_PERGUNTAS_DE_PRODUTOS))


class TestPerguntaDeFrameworkDoCargoAtual:
    def test_cargo_atual_sem_skills_gera_a_pergunta(self):
        experiencias = (_experiencia(periodo="2023 - Atual"),)

        perguntas = _do_tipo(perguntas_de_completude(experiencias, ()), TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO)

        assert [pergunta.experiencia_indice for pergunta in perguntas] == [0]

    def test_cargo_atual_com_skills_nao_gera_a_pergunta(self):
        experiencias = (_experiencia(periodo="2023 - Atual", skills=("Java",)),)

        perguntas = perguntas_de_completude(experiencias, ())

        assert _do_tipo(perguntas, TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO) == []

    def test_cargo_encerrado_nao_gera_a_pergunta(self):
        experiencias = (_experiencia(periodo="2020 - 2022"),)

        perguntas = perguntas_de_completude(experiencias, ())

        assert _do_tipo(perguntas, TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO) == []

    def test_periodo_ilegivel_nao_derruba_a_geracao(self):
        experiencias = (_experiencia(periodo="faz tempo"),)

        perguntas = perguntas_de_completude(experiencias, ())

        assert _do_tipo(perguntas, TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO) == []

    def test_projeto_pessoal_atual_nao_gera_a_pergunta(self):
        experiencias = (_experiencia(periodo="2023 - Atual", projeto_pessoal=True),)

        perguntas = perguntas_de_completude(experiencias, ())

        assert _do_tipo(perguntas, TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO) == []


class TestPerguntaDeVersaoDaTecnologia:
    def test_pergunta_pela_versao_na_primeira_experiencia_que_cita_a_tecnologia(self):
        experiencias = (_experiencia(skills=("Python",)), _experiencia(skills=("java", "Spring")))

        perguntas = _do_tipo(
            perguntas_de_completude(experiencias, ("Java",)), TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA
        )

        assert [(pergunta.experiencia_indice, pergunta.tecnologia) for pergunta in perguntas] == [(1, "Java")]

    def test_tecnologia_que_nenhuma_experiencia_cita_nao_gera_pergunta(self):
        experiencias = (_experiencia(skills=("Python",)),)

        perguntas = perguntas_de_completude(experiencias, ("Java",))

        assert _do_tipo(perguntas, TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA) == []

    def test_a_pergunta_nomeia_a_tecnologia_e_nao_sugere_uma_versao(self):
        experiencias = (_experiencia(skills=("Java",)),)

        pergunta = _do_tipo(
            perguntas_de_completude(experiencias, ("Java",)), TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA
        )[0]

        assert "Java" in pergunta.texto and not any(caractere.isdigit() for caractere in pergunta.texto)


class TestPerguntaDeCompletude:
    def test_texto_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            PerguntaDeCompletude(TipoDePerguntaDeCompletude.PRODUTOS, "  ", 0)


class PerfisFake(PerfilDeOrigemPort):
    def __init__(self, perfil):
        self._perfil = perfil

    def buscar(self, perfil_identificador):
        return self._perfil


def _analise_com_versao():
    return AnaliseVaga(
        requisitos=(
            RequisitoTecnico(
                nome="Java",
                categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
                tipo=TipoRequisitoTecnico.EXPLICITO,
                origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
                importancia=ImportanciaRequisito.OBRIGATORIO,
                importancia_incerta=False,
                versao=VersaoExigida("11", True),
            ),
        ),
        ambiguidade=(),
        texto_original="Java 11+.",
    )


class TestGerarPerguntasDeCompletude:
    def test_junta_as_tres_perguntas_a_partir_do_perfil_e_da_vaga(self):
        perfil = PerfilDeOrigem(
            termos_pessoais=(),
            resumo_profissional="Dev.",
            experiencias=(_experiencia(periodo="2023 - Atual", skills=("Java",)),),
            tecnologias=("Java",),
        )
        service = GerarPerguntasDeCompletude(PerfisFake(perfil))

        perguntas = service.executar(GerarPerguntasDeCompletudeInputDto("perfil-1", _analise_com_versao()))

        assert [pergunta.tipo for pergunta in perguntas] == [
            TipoDePerguntaDeCompletude.PRODUTOS,
            TipoDePerguntaDeCompletude.VERSAO_DA_TECNOLOGIA,
        ]

    def test_perfil_inexistente_levanta_erro(self):
        service = GerarPerguntasDeCompletude(PerfisFake(None))

        with pytest.raises(PerfilDeOrigemNaoEncontrado):
            service.executar(GerarPerguntasDeCompletudeInputDto("perfil-1", _analise_com_versao()))
