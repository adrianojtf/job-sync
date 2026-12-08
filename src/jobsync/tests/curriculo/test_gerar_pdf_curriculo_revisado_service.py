"""Testes do caso de uso GerarPdfCurriculoRevisado."""
from datetime import date
from unittest.mock import Mock

import pytest

from jobsync.curriculo import (
    ExperienciaAdaptada,
    GeradorPdfPort,
    RascunhoCurriculoAdaptado,
    SecaoCurriculo,
    TipoSecao,
)
from jobsync.curriculo.domain.pendencia_do_curriculo import (
    CodigoDePendencia,
    PendenciaDoCurriculo,
    SeveridadeDaPendencia,
)
from jobsync.curriculo.service_layer.gerar_pdf_curriculo_revisado import (
    GerarPdfCurriculoRevisado,
    GerarPdfCurriculoRevisadoInputDto,
    PendenciasCriticasNaoReconhecidas,
)


def _rascunho(nome_completo: str = "Ana Souza") -> RascunhoCurriculoAdaptado:
    return RascunhoCurriculoAdaptado(
        nome_completo=nome_completo,
        email="ana@ex.com",
        linkedin="",
        secoes=(SecaoCurriculo(TipoSecao.PERFIL, "Perfil", "Resumo revisado pelo usuário."),),
        experiencias=(
            ExperienciaAdaptada(
                cargo="Dev", empresa="TechCorp", periodo="2024", conquistas=("Texto editado.",)
            ),
        ),
    )


def _pendencia(severidade: SeveridadeDaPendencia) -> PendenciaDoCurriculo:
    return PendenciaDoCurriculo(
        codigo=CodigoDePendencia.OBRIGATORIO_SEM_EVIDENCIA,
        severidade=severidade,
        secao="Competências",
        mensagem="Requisito obrigatório sem evidência.",
        acao="Remova a menção ou confirme no perfil.",
    )


def _input_dto(**sobrescritas) -> GerarPdfCurriculoRevisadoInputDto:
    valores = {
        "rascunho": _rascunho(),
        "idioma_alvo": "pt",
        "cargo_alvo": "Engenheiro de Software",
        "empresa_alvo": "TechCorp",
        "data_referencia": date(2026, 11, 6),
    }
    valores.update(sobrescritas)
    return GerarPdfCurriculoRevisadoInputDto(**valores)


class TestGerarPdfCurriculoRevisado:
    def test_gera_pdf_a_partir_do_conteudo_revisado(self):
        gerador_pdf = Mock(spec=GeradorPdfPort)
        gerador_pdf.gerar.return_value = b"%PDF-revisado"
        rascunho = _rascunho()

        saida = GerarPdfCurriculoRevisado(gerador_pdf).executar(_input_dto(rascunho=rascunho))

        gerador_pdf.gerar.assert_called_once_with(rascunho.para_curriculo("pt"), "pt")
        assert saida.pdf_bytes == b"%PDF-revisado"

    def test_nome_do_arquivo_usa_o_nome_revisado(self):
        gerador_pdf = Mock(spec=GeradorPdfPort)
        gerador_pdf.gerar.return_value = b"%PDF"

        saida = GerarPdfCurriculoRevisado(gerador_pdf).executar(
            _input_dto(rascunho=_rascunho(nome_completo="Ana Corrigida"))
        )

        assert "AnaCorrigida" in saida.nome_arquivo.valor

    @pytest.mark.parametrize(
        ("campo", "valor", "mensagem"),
        [
            ("idioma_alvo", "es", "idioma"),
            ("cargo_alvo", " ", "cargo"),
            ("empresa_alvo", "", "empresa"),
        ],
    )
    def test_entrada_invalida_nao_gera_pdf(self, campo, valor, mensagem):
        gerador_pdf = Mock(spec=GeradorPdfPort)

        with pytest.raises(ValueError, match=mensagem):
            GerarPdfCurriculoRevisado(gerador_pdf).executar(_input_dto(**{campo: valor}))

        gerador_pdf.gerar.assert_not_called()


class TestCheckpointDasPendenciasCriticas:
    def test_com_critica_sem_reconhecimento_nao_gera_pdf(self):
        gerador_pdf = Mock(spec=GeradorPdfPort)
        rascunho = _rascunho().com_pendencias([_pendencia(SeveridadeDaPendencia.CRITICA)])

        with pytest.raises(PendenciasCriticasNaoReconhecidas) as erro:
            GerarPdfCurriculoRevisado(gerador_pdf).executar(_input_dto(rascunho=rascunho))

        assert erro.value.quantidade == 1
        gerador_pdf.gerar.assert_not_called()

    def test_com_critica_reconhecida_gera_pdf(self):
        gerador_pdf = Mock(spec=GeradorPdfPort)
        gerador_pdf.gerar.return_value = b"%PDF"
        rascunho = _rascunho().com_pendencias([_pendencia(SeveridadeDaPendencia.CRITICA)])

        saida = GerarPdfCurriculoRevisado(gerador_pdf).executar(
            _input_dto(rascunho=rascunho, criticas_reconhecidas=True)
        )

        assert saida.pdf_bytes == b"%PDF"

    def test_pendencia_de_atencao_nunca_bloqueia(self):
        gerador_pdf = Mock(spec=GeradorPdfPort)
        gerador_pdf.gerar.return_value = b"%PDF"
        rascunho = _rascunho().com_pendencias([_pendencia(SeveridadeDaPendencia.ATENCAO)])

        saida = GerarPdfCurriculoRevisado(gerador_pdf).executar(_input_dto(rascunho=rascunho))

        assert saida.pdf_bytes == b"%PDF"

    def test_o_log_traz_so_contagens(self, caplog):
        gerador_pdf = Mock(spec=GeradorPdfPort)
        gerador_pdf.gerar.return_value = b"%PDF"
        rascunho = _rascunho().com_pendencias([_pendencia(SeveridadeDaPendencia.CRITICA)])

        with caplog.at_level("INFO"):
            GerarPdfCurriculoRevisado(gerador_pdf).executar(
                _input_dto(rascunho=rascunho, criticas_reconhecidas=True)
            )

        assert "criticas=1" in caplog.text
        assert "Texto editado." not in caplog.text
