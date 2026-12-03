"""Testes do caso de uso AnalisarAtsVaga."""

import pytest

from jobsync.curriculo.service_layer.analisar_ats_vaga import AnalisarAtsVaga, AnalisarAtsVagaInputDto
from jobsync.ats_score import ResultadoAtsScore
from jobsync.ats_score.domain.calcular_ats_score_service import CalcularAtsScore
from jobsync.curriculo import Curriculo, SecaoCurriculo, TipoSecao
from jobsync.curriculo.domain.extrator_curriculo_port import ExtratorCurriculoPort
from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo, TipoDeEvidencia
from jobsync.curriculo.domain.gerar_sugestoes_ats_port import GerarSugestoesAtsPort
from jobsync.curriculo.domain.sugestoes_ats import SugestoesAts
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort


class ExtratorFake(ExtratorCurriculoPort):
    def __init__(self, curriculo: Curriculo):
        self._curriculo = curriculo
        self.recebeu_pdf: bytes | None = None

    def extrair(self, conteudo_pdf: bytes) -> Curriculo:
        self.recebeu_pdf = conteudo_pdf
        return self._curriculo


class JobDescriptionAnalyzerFake(JobDescriptionAnalyzerPort):
    def __init__(self, analise: AnaliseVaga):
        self._analise = analise
        self.recebeu_descricao: str | None = None

    def analisar(self, descricao_vaga: str) -> AnaliseVaga:
        self.recebeu_descricao = descricao_vaga
        return self._analise


class GerarSugestoesAtsFake(GerarSugestoesAtsPort):
    def __init__(self, sugestoes: tuple[str, ...]):
        self._sugestoes = sugestoes
        self.chamada: tuple[Curriculo, AnaliseVaga, ResultadoAtsScore] | None = None

    def gerar(
        self, curriculo: Curriculo, analise_vaga: AnaliseVaga, resultado_ats: ResultadoAtsScore
    ) -> tuple[str, ...]:
        self.chamada = (curriculo, analise_vaga, resultado_ats)
        return self._sugestoes


def _curriculo() -> Curriculo:
    return Curriculo(
        nome_completo="Fulano de Tal",
        email="fulano@example.com",
        linkedin="linkedin.com/in/fulano",
        secoes=(SecaoCurriculo(TipoSecao.TECNOLOGIAS, "Tecnologias", "Python, Docker"),),
    )


def _analise_com_requisito_faltante() -> AnaliseVaga:
    return AnaliseVaga(
        requisitos=(
            RequisitoTecnico(
                nome="Kubernetes",
                categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
                tipo=TipoRequisitoTecnico.EXPLICITO,
                origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
            ),
        ),
        ambiguidade=(),
        texto_original="Vaga que exige Kubernetes",
    )


class TestAnalisarAtsVaga:
    def test_executa_pipeline_completo_sem_adaptar_secoes(self):
        curriculo = _curriculo()
        extrator = ExtratorFake(curriculo)
        analise = _analise_com_requisito_faltante()
        analisador = JobDescriptionAnalyzerFake(analise)
        gerador_sugestoes = GerarSugestoesAtsFake(("Adicione Kubernetes na seção de Tecnologias.",))
        use_case = AnalisarAtsVaga(
            extrator=extrator,
            analisador_vaga=analisador,
            calcular_ats_score=CalcularAtsScore(),
            gerador_sugestoes=gerador_sugestoes,
        )

        resultado = use_case.executar(
            AnalisarAtsVagaInputDto(pdf_curriculo=b"conteudo-pdf", descricao_vaga="Vaga que exige Kubernetes")
        )

        assert extrator.recebeu_pdf == b"conteudo-pdf"
        assert analisador.recebeu_descricao == "Vaga que exige Kubernetes"
        assert resultado.curriculo == curriculo
        assert resultado.analise_vaga == analise
        assert resultado.resultado_ats.nota == 0
        assert [r.nome for r in resultado.resultado_ats.requisitos_faltantes] == ["Kubernetes"]
        assert resultado.sugestoes == ("Adicione Kubernetes na seção de Tecnologias.",)
        assert resultado.ajustes_de_redacao == ("Adicione Kubernetes na seção de Tecnologias.",)
        assert resultado.lacunas == ()
        assert gerador_sugestoes.chamada == (curriculo, analise, resultado.resultado_ats)

    def test_descricao_vaga_vazia_gera_erro(self):
        use_case = AnalisarAtsVaga(
            extrator=ExtratorFake(_curriculo()),
            analisador_vaga=JobDescriptionAnalyzerFake(_analise_com_requisito_faltante()),
            calcular_ats_score=CalcularAtsScore(),
            gerador_sugestoes=GerarSugestoesAtsFake(("sugestoes",)),
        )

        with pytest.raises(ValueError, match="descrição da vaga"):
            use_case.executar(AnalisarAtsVagaInputDto(pdf_curriculo=b"pdf", descricao_vaga="   "))

    def test_pdf_vazio_gera_erro(self):
        use_case = AnalisarAtsVaga(
            extrator=ExtratorFake(_curriculo()),
            analisador_vaga=JobDescriptionAnalyzerFake(_analise_com_requisito_faltante()),
            calcular_ats_score=CalcularAtsScore(),
            gerador_sugestoes=GerarSugestoesAtsFake(("sugestoes",)),
        )

        with pytest.raises(ValueError, match="PDF"):
            use_case.executar(AnalisarAtsVagaInputDto(pdf_curriculo=b"", descricao_vaga="vaga"))

    def test_curriculo_pre_montado_pula_extracao_via_ia(self):
        curriculo = _curriculo()
        extrator = ExtratorFake(curriculo)
        use_case = AnalisarAtsVaga(
            extrator=extrator,
            analisador_vaga=JobDescriptionAnalyzerFake(_analise_com_requisito_faltante()),
            calcular_ats_score=CalcularAtsScore(),
            gerador_sugestoes=GerarSugestoesAtsFake(("sugestoes",)),
        )

        resultado = use_case.executar(
            AnalisarAtsVagaInputDto(curriculo_pre_montado=curriculo, descricao_vaga="Vaga que exige Kubernetes")
        )

        assert extrator.recebeu_pdf is None
        assert resultado.curriculo == curriculo


class GerarSugestoesAtsComAchadosFake(GerarSugestoesAtsPort):
    def __init__(self, achados):
        self._achados = achados
        self.experiencias_recebidas = None

    def gerar(self, curriculo, analise_vaga, resultado_ats):
        return ()

    def gerar_separadas(self, curriculo, analise_vaga, resultado_ats, experiencias=()):
        self.experiencias_recebidas = experiencias
        return SugestoesAts(lacunas=("Kubernetes: sem evidência",), achados=self._achados)


class TestAnalisarAtsVagaAchados:
    def test_propaga_experiencias_ao_gerador_e_devolve_os_achados(self):
        achado = AchadoAts("Kubernetes", True, DestinoDoConteudo.SKILL, TipoDeEvidencia.USO, 0)
        gerador = GerarSugestoesAtsComAchadosFake((achado,))
        use_case = AnalisarAtsVaga(
            extrator=ExtratorFake(_curriculo()),
            analisador_vaga=JobDescriptionAnalyzerFake(_analise_com_requisito_faltante()),
            calcular_ats_score=CalcularAtsScore(),
            gerador_sugestoes=gerador,
        )

        resultado = use_case.executar(
            AnalisarAtsVagaInputDto(
                descricao_vaga="Vaga que exige Kubernetes",
                curriculo_pre_montado=_curriculo(),
                experiencias=("Dev - Acme",),
            )
        )

        assert gerador.experiencias_recebidas == ("Dev - Acme",)
        assert resultado.achados == (achado,)

    def test_sem_experiencias_informadas_o_padrao_e_vazio(self):
        assert AnalisarAtsVagaInputDto(descricao_vaga="vaga").experiencias == ()


class TestAnalisarAtsVagaMedicao:
    def test_mede_cada_etapa_e_o_total_sem_expor_dados_do_candidato(self, caplog):
        import logging

        use_case = AnalisarAtsVaga(
            extrator=ExtratorFake(_curriculo()),
            analisador_vaga=JobDescriptionAnalyzerFake(_analise_com_requisito_faltante()),
            calcular_ats_score=CalcularAtsScore(),
            gerador_sugestoes=GerarSugestoesAtsFake(("sugestoes",)),
        )

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            use_case.executar(
                AnalisarAtsVagaInputDto(pdf_curriculo=b"pdf", descricao_vaga="Vaga que exige Kubernetes")
            )

        mensagens = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao"]
        etapas = [m.split()[0] for m in mensagens]
        assert etapas == [
            "etapa=extrair_curriculo",
            "etapa=analisar_vaga",
            "etapa=calcular_ats_score",
            "etapa=gerar_sugestoes_ats",
            "etapa=analisar_ats_vaga",
        ]
        assert all("Fulano" not in m and "Kubernetes" not in m for m in mensagens)
