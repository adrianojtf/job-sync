import logging
from unittest.mock import MagicMock

import pytest

from jobsync.vaga import AnaliseVaga
from jobsync.vaga.adapters.analisador_de_vaga_com_cache import AnalisadorDeVagaComCache
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort
from jobsync.vaga.service_layer.pre_analisar_vaga import PreAnalisarVaga, PreAnalisarVagaInputDto


def _analisador_que_devolve_a_descricao() -> MagicMock:
    analisador = MagicMock(spec=JobDescriptionAnalyzerPort)
    analisador.analisar.side_effect = lambda descricao: AnaliseVaga((), (), descricao)
    return analisador


def _entrada(descricao: str = "Vaga Python", perfil: str = "perfil-1") -> PreAnalisarVagaInputDto:
    return PreAnalisarVagaInputDto(descricao_vaga=descricao, perfil_identificador=perfil)


class TestPreAnalisarVaga:
    def test_pede_a_analise_da_descricao_ao_analisador(self):
        analisador = _analisador_que_devolve_a_descricao()

        PreAnalisarVaga(analisador).executar(_entrada("Vaga Python"))

        analisador.analisar.assert_called_once_with("Vaga Python")

    def test_aquece_o_cache_para_a_adaptacao_da_mesma_vaga(self):
        delegado = _analisador_que_devolve_a_descricao()
        analisador = AnalisadorDeVagaComCache(delegado)

        PreAnalisarVaga(analisador).executar(_entrada("Vaga Python"))
        analise = analisador.analisar("Vaga Python")

        assert analise.texto_original == "Vaga Python"
        assert delegado.analisar.call_count == 1

    @pytest.mark.parametrize("descricao", ["", "   ", "\n\t"])
    def test_descricao_vazia_gera_erro_de_validacao_sem_chamar_o_analisador(self, descricao):
        analisador = _analisador_que_devolve_a_descricao()

        with pytest.raises(ValueError, match="descrição"):
            PreAnalisarVaga(analisador).executar(_entrada(descricao))

        analisador.analisar.assert_not_called()

    @pytest.mark.parametrize("perfil", ["", "  "])
    def test_perfil_vazio_gera_erro_de_validacao(self, perfil):
        analisador = _analisador_que_devolve_a_descricao()

        with pytest.raises(ValueError, match="perfil"):
            PreAnalisarVaga(analisador).executar(_entrada(perfil=perfil))

        analisador.analisar.assert_not_called()

    @pytest.mark.parametrize("erro", [RuntimeError("OpenAI fora do ar"), ValueError("JSON inválido"), KeyError("x")])
    def test_falha_do_analisador_nao_vaza(self, erro):
        analisador = MagicMock(spec=JobDescriptionAnalyzerPort)
        analisador.analisar.side_effect = erro

        PreAnalisarVaga(analisador).executar(_entrada())

        analisador.analisar.assert_called_once()

    def test_falha_do_analisador_gera_um_warning_sem_o_texto_da_vaga_nem_a_mensagem_do_erro(self, caplog):
        analisador = MagicMock(spec=JobDescriptionAnalyzerPort)
        analisador.analisar.side_effect = RuntimeError("segredo do provedor")

        with caplog.at_level(logging.DEBUG):
            PreAnalisarVaga(analisador).executar(_entrada("Texto sigiloso da vaga"))

        avisos = [registro for registro in caplog.records if registro.levelno == logging.WARNING]
        assert len(avisos) == 1
        mensagem = avisos[0].getMessage()
        assert "RuntimeError" in mensagem
        assert "sigiloso" not in mensagem
        assert "segredo" not in mensagem
        assert avisos[0].exc_info is None

    def test_falha_nao_e_guardada_e_a_adaptacao_seguinte_tenta_de_novo(self):
        delegado = MagicMock(spec=JobDescriptionAnalyzerPort)
        delegado.analisar.side_effect = [RuntimeError("fora"), AnaliseVaga((), (), "Vaga Python")]
        analisador = AnalisadorDeVagaComCache(delegado)

        PreAnalisarVaga(analisador).executar(_entrada("Vaga Python"))
        analise = analisador.analisar("Vaga Python")

        assert analise.texto_original == "Vaga Python"
        assert delegado.analisar.call_count == 2
