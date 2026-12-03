import logging
import threading
import time
from unittest.mock import MagicMock

import pytest

from jobsync.vaga import AnaliseVaga
from jobsync.vaga.adapters.analisador_de_vaga_com_cache import AnalisadorDeVagaComCache
from jobsync.vaga.domain.job_description_analyzer_port import JobDescriptionAnalyzerPort


class RelogioFake:
    def __init__(self, agora: float = 1_000.0):
        self.agora = agora

    def __call__(self) -> float:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += segundos


def _analise(texto: str) -> AnaliseVaga:
    return AnaliseVaga((), (), texto)


def _delegado_que_devolve_a_propria_descricao() -> MagicMock:
    delegado = MagicMock(spec=JobDescriptionAnalyzerPort)
    delegado.analisar.side_effect = _analise
    return delegado


class TestAnalisadorDeVagaComCache:
    def test_primeira_analise_chama_o_delegado_e_devolve_o_resultado(self):
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado)

        resultado = analisador.analisar("Vaga Python")

        assert resultado == _analise("Vaga Python")
        delegado.analisar.assert_called_once_with("Vaga Python")

    def test_segunda_analise_da_mesma_descricao_nao_chama_o_delegado(self):
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado)
        primeira = analisador.analisar("Vaga Python")

        segunda = analisador.analisar("Vaga Python")

        assert segunda is primeira
        assert delegado.analisar.call_count == 1

    def test_espacos_nas_pontas_da_descricao_nao_mudam_a_chave(self):
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado)
        analisador.analisar("Vaga Python")

        analisador.analisar("  Vaga Python \n")

        assert delegado.analisar.call_count == 1

    def test_descricoes_diferentes_nao_colidem(self):
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado)

        python = analisador.analisar("Vaga Python")
        java = analisador.analisar("Vaga Java")

        assert python.texto_original == "Vaga Python"
        assert java.texto_original == "Vaga Java"
        assert delegado.analisar.call_count == 2

    def test_refaz_a_analise_depois_que_a_validade_expira(self):
        relogio = RelogioFake()
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado, validade_s=1200, relogio=relogio)
        analisador.analisar("Vaga Python")
        relogio.avancar(1199)
        analisador.analisar("Vaga Python")
        relogio.avancar(2)

        analisador.analisar("Vaga Python")

        assert delegado.analisar.call_count == 2

    def test_validade_padrao_e_de_20_minutos(self):
        relogio = RelogioFake()
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado, relogio=relogio)
        analisador.analisar("Vaga Python")
        relogio.avancar(1199)
        analisador.analisar("Vaga Python")
        assert delegado.analisar.call_count == 1

        relogio.avancar(2)
        analisador.analisar("Vaga Python")

        assert delegado.analisar.call_count == 2

    def test_descarta_a_entrada_mais_antiga_ao_passar_do_limite(self):
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado, maximo=2)
        analisador.analisar("A")
        analisador.analisar("B")
        analisador.analisar("C")
        delegado.analisar.reset_mock()

        analisador.analisar("B")
        analisador.analisar("C")
        analisador.analisar("A")

        assert [chamada.args[0] for chamada in delegado.analisar.call_args_list] == ["A"]

    def test_falha_do_delegado_sobe_e_nao_e_guardada(self):
        delegado = MagicMock(spec=JobDescriptionAnalyzerPort)
        delegado.analisar.side_effect = [RuntimeError("indisponível"), _analise("Vaga Python")]
        analisador = AnalisadorDeVagaComCache(delegado)

        with pytest.raises(RuntimeError, match="indisponível"):
            analisador.analisar("Vaga Python")
        resultado = analisador.analisar("Vaga Python")

        assert resultado == _analise("Vaga Python")
        assert delegado.analisar.call_count == 2

    def test_chamadas_simultaneas_da_mesma_vaga_chamam_o_delegado_uma_vez(self):
        entrou = threading.Event()
        liberar = threading.Event()
        delegado = MagicMock(spec=JobDescriptionAnalyzerPort)

        def analisar_devagar(descricao: str) -> AnaliseVaga:
            entrou.set()
            liberar.wait(timeout=5)
            return _analise(descricao)

        delegado.analisar.side_effect = analisar_devagar
        analisador = AnalisadorDeVagaComCache(delegado)
        resultados: list[AnaliseVaga] = []

        def pedir() -> None:
            resultados.append(analisador.analisar("Vaga Python"))

        primeira = threading.Thread(target=pedir)
        primeira.start()
        assert entrou.wait(timeout=5)
        outras = [threading.Thread(target=pedir) for _ in range(7)]
        for thread in outras:
            thread.start()
        time.sleep(0.05)
        liberar.set()
        for thread in [primeira, *outras]:
            thread.join(timeout=5)

        assert delegado.analisar.call_count == 1
        assert len(resultados) == 8
        assert all(resultado is resultados[0] for resultado in resultados)

    def test_quem_espera_uma_chamada_que_falha_recebe_o_mesmo_erro_e_nada_e_guardado(self):
        entrou = threading.Event()
        liberar = threading.Event()
        delegado = MagicMock(spec=JobDescriptionAnalyzerPort)

        def falhar_devagar(descricao: str) -> AnaliseVaga:
            entrou.set()
            liberar.wait(timeout=5)
            raise RuntimeError("indisponível")

        delegado.analisar.side_effect = falhar_devagar
        analisador = AnalisadorDeVagaComCache(delegado)
        erros: list[BaseException] = []

        def pedir() -> None:
            try:
                analisador.analisar("Vaga Python")
            except RuntimeError as erro:
                erros.append(erro)

        primeira = threading.Thread(target=pedir)
        primeira.start()
        assert entrou.wait(timeout=5)
        segunda = threading.Thread(target=pedir)
        segunda.start()
        time.sleep(0.05)
        liberar.set()
        primeira.join(timeout=5)
        segunda.join(timeout=5)
        delegado.analisar.side_effect = lambda descricao: _analise(descricao)
        depois = analisador.analisar("Vaga Python")

        assert len(erros) == 2
        assert delegado.analisar.call_count == 2
        assert depois == _analise("Vaga Python")

    def test_registra_miss_e_hit_no_logger_de_medicao_sem_o_texto_da_vaga(self, caplog):
        delegado = _delegado_que_devolve_a_propria_descricao()
        analisador = AnalisadorDeVagaComCache(delegado)

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            analisador.analisar("Texto secreto da vaga")
            analisador.analisar("Texto secreto da vaga")

        linhas = [registro.getMessage() for registro in caplog.records if registro.name == "jobsync.medicao"]
        assert len(linhas) == 2
        assert "etapa=cache_analise_vaga" in linhas[0] and "cache=miss" in linhas[0]
        assert "etapa=cache_analise_vaga" in linhas[1] and "cache=hit" in linhas[1]
        assert all("secreto" not in linha for linha in linhas)

    def test_registra_espera_quando_outra_chamada_da_mesma_vaga_esta_em_andamento(self, caplog):
        entrou = threading.Event()
        liberar = threading.Event()
        delegado = MagicMock(spec=JobDescriptionAnalyzerPort)

        def analisar_devagar(descricao: str) -> AnaliseVaga:
            entrou.set()
            liberar.wait(timeout=5)
            return _analise(descricao)

        delegado.analisar.side_effect = analisar_devagar
        analisador = AnalisadorDeVagaComCache(delegado)

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            primeira = threading.Thread(target=analisador.analisar, args=("Vaga Python",))
            primeira.start()
            assert entrou.wait(timeout=5)
            segunda = threading.Thread(target=analisador.analisar, args=("Vaga Python",))
            segunda.start()
            time.sleep(0.05)
            liberar.set()
            primeira.join(timeout=5)
            segunda.join(timeout=5)

        linhas = [registro.getMessage() for registro in caplog.records if registro.name == "jobsync.medicao"]
        assert any("cache=miss" in linha for linha in linhas)
        assert any("cache=espera" in linha for linha in linhas)

    def test_e_uma_implementacao_da_porta_de_analise_de_vaga(self):
        analisador = AnalisadorDeVagaComCache(_delegado_que_devolve_a_propria_descricao())

        assert isinstance(analisador, JobDescriptionAnalyzerPort)
