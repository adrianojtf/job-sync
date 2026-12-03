import logging
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from jobsync.entrypoints.api import dependencies
from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.entrypoints.api.configuracao_de_log import FORMATO_DO_LOG, configurar_log
from jobsync.vaga.adapters.analisador_de_vaga_com_cache import AnalisadorDeVagaComCache


class TestClientesDeProcesso:
    def test_cliente_openai_e_criado_uma_vez_e_reaproveitado(self):
        with patch.object(dependencies, "ClienteOpenAI") as fabrica:
            primeiro = dependencies.obter_cliente_openai()
            segundo = dependencies.obter_cliente_openai()

        assert primeiro is segundo
        fabrica.assert_called_once_with()

    def test_cliente_jev_e_criado_uma_vez_e_reaproveitado(self):
        with patch.object(dependencies, "ClienteJev") as fabrica:
            primeiro = dependencies.obter_cliente_jev()
            segundo = dependencies.obter_cliente_jev()

        assert primeiro is segundo
        fabrica.assert_called_once_with()

    def test_falta_de_chave_do_openai_nao_e_guardada_e_a_proxima_tentativa_cria_o_cliente(self):
        with patch.object(dependencies, "ClienteOpenAI", side_effect=[ValueError("sem chave"), MagicMock()]) as fabrica:
            with pytest.raises(ValueError, match="sem chave"):
                dependencies.obter_cliente_openai()
            dependencies.obter_cliente_openai()

        assert fabrica.call_count == 2

    def test_falta_de_chave_do_jev_nao_e_guardada(self):
        with patch.object(dependencies, "ClienteJev", side_effect=[ValueError("sem chave"), MagicMock()]) as fabrica:
            with pytest.raises(ValueError, match="sem chave"):
                dependencies.obter_cliente_jev()
            dependencies.obter_cliente_jev()

        assert fabrica.call_count == 2


class TestAnalisadorDeVagaDeProcesso:
    def test_devolve_o_analisador_com_cache_e_a_mesma_instancia_a_cada_chamada(self):
        with patch.object(dependencies, "obter_cliente_openai"), patch.object(dependencies, "obter_cliente_jev"):
            primeiro = dependencies._obter_analisador_de_vaga()
            segundo = dependencies._obter_analisador_de_vaga()

        assert isinstance(primeiro, AnalisadorDeVagaComCache)
        assert primeiro is segundo

    def test_usa_validade_e_limite_padrao_do_cache(self):
        with patch.object(dependencies, "obter_cliente_openai"), patch.object(dependencies, "obter_cliente_jev"):
            with patch.object(dependencies, "AnalisadorDeVagaComCache") as cache, patch.dict(os.environ):
                os.environ.pop("JOBSYNC_CACHE_ANALISE_VAGA_TTL_S", None)
                os.environ.pop("JOBSYNC_CACHE_ANALISE_VAGA_MAX", None)
                dependencies._obter_analisador_de_vaga()

        assert cache.call_args.kwargs == {"validade_s": 1200.0, "maximo": 128}

    def test_le_validade_e_limite_do_cache_do_ambiente(self):
        ambiente = {"JOBSYNC_CACHE_ANALISE_VAGA_TTL_S": "300", "JOBSYNC_CACHE_ANALISE_VAGA_MAX": "16"}
        with patch.object(dependencies, "obter_cliente_openai"), patch.object(dependencies, "obter_cliente_jev"):
            with patch.object(dependencies, "AnalisadorDeVagaComCache") as cache, patch.dict(os.environ, ambiente):
                dependencies._obter_analisador_de_vaga()

        assert cache.call_args.kwargs == {"validade_s": 300.0, "maximo": 16}

    def test_valor_invalido_do_cache_gera_erro_que_nomeia_a_variavel(self):
        with patch.object(dependencies, "obter_cliente_openai"), patch.object(dependencies, "obter_cliente_jev"):
            with patch.dict(os.environ, {"JOBSYNC_CACHE_ANALISE_VAGA_MAX": "muitas"}):
                with pytest.raises(ValueError, match="JOBSYNC_CACHE_ANALISE_VAGA_MAX"):
                    dependencies._obter_analisador_de_vaga()

    def test_o_analisador_de_vaga_usa_o_cliente_openai_de_processo(self):
        cliente_openai = MagicMock()
        with patch.object(dependencies, "obter_cliente_openai", return_value=cliente_openai):
            with patch.object(dependencies, "obter_cliente_jev"):
                with patch.object(dependencies, "JobDescriptionAnalyzerClient") as analisador:
                    dependencies._obter_analisador_de_vaga()

        assert analisador.call_args.kwargs["cliente_openai"] is cliente_openai


class TestExecutorDeTarefasDeProcesso:
    def test_devolve_o_executor_em_threads_e_a_mesma_instancia_a_cada_chamada(self):
        primeiro = dependencies.obter_executor_de_tarefas()
        segundo = dependencies.obter_executor_de_tarefas()

        assert isinstance(primeiro, ExecutorDeTarefasEmThreads)
        assert primeiro is segundo

    def test_le_o_teto_de_chamadas_do_ambiente(self):
        with patch.object(dependencies, "ExecutorDeTarefasEmThreads") as fabrica:
            dependencies.obter_executor_de_tarefas()

        fabrica.do_ambiente.assert_called_once_with()

    def test_teto_invalido_gera_erro_que_nomeia_a_variavel(self):
        with patch.dict(os.environ, {"JOBSYNC_MAX_CHAMADAS_IA": "muitas"}):
            with pytest.raises(ValueError, match="JOBSYNC_MAX_CHAMADAS_IA"):
                dependencies.obter_executor_de_tarefas()


class TestPreAnaliseDeVagaDeProcesso:
    def test_o_limitador_e_unico_por_processo_e_separado_do_limitador_da_leitura(self):
        primeiro = dependencies.obter_limitador_pre_analise_vaga()
        segundo = dependencies.obter_limitador_pre_analise_vaga()

        assert primeiro is segundo
        assert primeiro is not dependencies.obter_limitador_leitura_vaga()

    def test_o_limitador_usa_os_limites_configurados_para_a_leitura_de_vaga(self):
        with patch.object(dependencies, "obter_configuracao_leitura_vaga") as configuracao:
            configuracao.return_value.limite_por_minuto = 3
            configuracao.return_value.limite_por_dia = 30
            with patch.object(dependencies, "LimitadorLeituraVagaEmMemoria") as limitador:
                dependencies.obter_limitador_pre_analise_vaga()

        limitador.assert_called_once_with(limite_por_minuto=3, limite_por_dia=30)

    def test_o_caso_de_uso_usa_o_mesmo_analisador_da_adaptacao_e_do_ats(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "chave-de-teste", "TYPESAFE_API_KEY": "chave-de-teste"}):
            pre_analise = dependencies.obter_service_pre_analisar_vaga()
            adaptacao = dependencies.obter_service_adaptar_curriculo()
            ats = dependencies.obter_service_analisar_ats_vaga()

        assert pre_analise._analisador is adaptacao._analisador_vaga
        assert pre_analise._analisador is ats._analisador_vaga


class TestCasosDeUsoCompartilhamOCache:
    @pytest.fixture
    def ambiente_com_chaves(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "chave-de-teste", "TYPESAFE_API_KEY": "chave-de-teste"}):
            yield

    def test_adaptacao_e_ats_usam_o_mesmo_analisador_de_vaga(self, ambiente_com_chaves):
        adaptacao = dependencies.obter_service_adaptar_curriculo()
        ats = dependencies.obter_service_analisar_ats_vaga()

        assert adaptacao._analisador_vaga is ats._analisador_vaga
        assert isinstance(adaptacao._analisador_vaga, AnalisadorDeVagaComCache)

    def test_duas_requisicoes_seguidas_reaproveitam_o_analisador(self, ambiente_com_chaves):
        primeira = dependencies.obter_service_adaptar_curriculo()
        segunda = dependencies.obter_service_adaptar_curriculo()

        assert primeira is not segunda
        assert primeira._analisador_vaga is segunda._analisador_vaga

    def test_os_clientes_de_ia_dos_dois_fluxos_usam_o_cliente_openai_de_processo(self, ambiente_com_chaves):
        cliente_openai = dependencies.obter_cliente_openai()

        adaptacao = dependencies.obter_service_adaptar_curriculo()
        ats = dependencies.obter_service_analisar_ats_vaga()

        assert adaptacao._extrator._cliente_openai is cliente_openai
        assert adaptacao._ajustador_texto._cliente_openai is cliente_openai
        assert adaptacao._ajustador_experiencia._cliente_openai is cliente_openai
        assert adaptacao._identificador_equivalencias._cliente_openai is cliente_openai
        assert ats._extrator._cliente_openai is cliente_openai
        assert ats._gerador_sugestoes._cliente_openai is cliente_openai

    def test_a_adaptacao_usa_o_executor_em_threads_de_processo(self, ambiente_com_chaves):
        primeira = dependencies.obter_service_adaptar_curriculo()
        segunda = dependencies.obter_service_adaptar_curriculo()

        assert primeira._executor is dependencies.obter_executor_de_tarefas()
        assert segunda._executor is primeira._executor

    def test_os_avaliadores_jev_usam_o_cliente_jev_de_processo(self, ambiente_com_chaves):
        cliente_jev = dependencies.obter_cliente_jev()

        adaptacao = dependencies.obter_service_adaptar_curriculo()

        assert adaptacao._avaliador_descricao_vaga._cliente_jev is cliente_jev
        assert adaptacao._avaliador_experiencia._cliente_jev is cliente_jev

    def test_sem_a_chave_do_jev_a_adaptacao_segue_com_avaliacoes_indisponiveis(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "chave-de-teste"}):
            os.environ.pop("TYPESAFE_API_KEY", None)

            adaptacao = dependencies.obter_service_adaptar_curriculo()

        assert adaptacao._avaliador_descricao_vaga is None
        assert adaptacao._avaliador_experiencia is None


class TestSugestoesAtsEmLotesDeProcesso:
    @pytest.fixture
    def ambiente_com_chaves(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "chave-de-teste", "TYPESAFE_API_KEY": "chave-de-teste"}):
            os.environ.pop("ATS_SUGESTOES_TAMANHO_LOTE", None)
            os.environ.pop("ATS_SUGESTOES_LIMIAR_LOTES", None)
            yield

    def test_o_gerador_usa_o_executor_de_processo(self, ambiente_com_chaves):
        ats = dependencies.obter_service_analisar_ats_vaga()

        assert ats._gerador_sugestoes._executor is dependencies.obter_executor_de_tarefas()

    def test_usa_lotes_de_7_a_partir_de_9_requisitos_por_padrao(self, ambiente_com_chaves):
        ats = dependencies.obter_service_analisar_ats_vaga()

        assert ats._gerador_sugestoes._tamanho_lote == 7
        assert ats._gerador_sugestoes._limiar_lotes == 8

    def test_le_tamanho_e_limiar_do_ambiente(self, ambiente_com_chaves):
        with patch.dict(os.environ, {"ATS_SUGESTOES_TAMANHO_LOTE": "5", "ATS_SUGESTOES_LIMIAR_LOTES": "10"}):
            ats = dependencies.obter_service_analisar_ats_vaga()

        assert ats._gerador_sugestoes._tamanho_lote == 5
        assert ats._gerador_sugestoes._limiar_lotes == 10

    def test_tamanho_zero_desliga_os_lotes(self, ambiente_com_chaves):
        with patch.dict(os.environ, {"ATS_SUGESTOES_TAMANHO_LOTE": "0"}):
            ats = dependencies.obter_service_analisar_ats_vaga()

        assert ats._gerador_sugestoes._tamanho_lote == 0

    @pytest.mark.parametrize("nome", ["ATS_SUGESTOES_TAMANHO_LOTE", "ATS_SUGESTOES_LIMIAR_LOTES"])
    def test_valor_invalido_gera_erro_que_nomeia_a_variavel(self, ambiente_com_chaves, nome):
        with patch.dict(os.environ, {nome: "muitos"}):
            with pytest.raises(ValueError, match=nome):
                dependencies.obter_service_analisar_ats_vaga()


class TestConfiguracaoDeLog:
    def test_configura_o_log_raiz_em_info_com_o_nome_da_thread(self):
        with patch.object(logging, "basicConfig") as configurar:
            configurar_log()

        configurar.assert_called_once_with(level=logging.INFO, format=FORMATO_DO_LOG)
        assert "%(threadName)s" in FORMATO_DO_LOG

    def test_o_servico_de_adaptacao_nao_configura_o_log_ao_ser_importado(self):
        raiz_do_codigo = Path(dependencies.__file__).resolve().parents[3]
        codigo = (
            "import logging\n"
            "import jobsync.curriculo.service_layer.adaptar_curriculo_para_vaga.service\n"
            "print(len(logging.getLogger().handlers))\n"
        )

        resultado = subprocess.run(
            [sys.executable, "-c", codigo],
            env={**os.environ, "PYTHONPATH": str(raiz_do_codigo)},
            capture_output=True,
            text=True,
            check=True,
        )

        assert resultado.stdout.strip() == "0"
