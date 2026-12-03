import threading
import time

import pytest

from jobsync.shared_kernel.adapters.executor_de_tarefas_em_threads import ExecutorDeTarefasEmThreads
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorSequencial


class ContadorDeConcorrencia:
    def __init__(self):
        self._trava = threading.Lock()
        self._atual = 0
        self.maximo = 0

    def tarefa(self, resultado, duracao_s: float = 0.02):
        def executar():
            with self._trava:
                self._atual += 1
                self.maximo = max(self.maximo, self._atual)
            time.sleep(duracao_s)
            with self._trava:
                self._atual -= 1
            return resultado

        return executar


def _falhar(erro: Exception):
    def executar():
        raise erro

    return executar


class TestExecutorSequencial:
    def test_devolve_os_resultados_na_ordem_de_entrada(self):
        executor = ExecutorSequencial()

        resultados = executor.executar_todas([lambda: "a", lambda: "b", lambda: "c"])

        assert resultados == ("a", "b", "c")

    def test_roda_as_tarefas_uma_por_vez_na_thread_chamadora(self):
        executor = ExecutorSequencial()
        threads = []

        executor.executar_todas([lambda: threads.append(threading.current_thread()) for _ in range(3)])

        assert threads == [threading.current_thread()] * 3

    def test_relanca_a_primeira_excecao_e_nao_executa_as_seguintes(self):
        executor = ExecutorSequencial()
        executadas = []
        erro = RuntimeError("falhou")

        with pytest.raises(RuntimeError) as capturado:
            executor.executar_todas([lambda: executadas.append(1), _falhar(erro), lambda: executadas.append(3)])

        assert capturado.value is erro
        assert executadas == [1]

    def test_sem_tarefas_devolve_tupla_vazia(self):
        assert ExecutorSequencial().executar_todas([]) == ()


class TestExecutorDeTarefasEmThreads:
    def test_devolve_os_resultados_na_ordem_de_entrada_mesmo_se_terminam_fora_de_ordem(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=4)

        def devagar(resultado, espera_s):
            def executar():
                time.sleep(espera_s)
                return resultado

            return executar

        resultados = executor.executar_todas([devagar("a", 0.06), devagar("b", 0.03), devagar("c", 0.0)])

        assert resultados == ("a", "b", "c")

    def test_sem_tarefas_devolve_tupla_vazia(self):
        assert ExecutorDeTarefasEmThreads().executar_todas([]) == ()

    def test_roda_tarefas_independentes_ao_mesmo_tempo(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=3)
        barreira = threading.Barrier(3, timeout=5)

        resultados = executor.executar_todas([lambda i=i: (barreira.wait(), i)[1] for i in range(3)])

        assert resultados == (0, 1, 2)

    def test_relanca_a_excecao_da_tarefa_que_falhou(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=3)
        erro = ValueError("resposta inválida")

        with pytest.raises(ValueError) as capturado:
            executor.executar_todas([lambda: "ok", _falhar(erro), lambda: "ok"])

        assert capturado.value is erro

    def test_na_primeira_excecao_as_tarefas_que_nao_comecaram_nao_rodam(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=1)
        executadas = []

        with pytest.raises(RuntimeError):
            executor.executar_todas(
                [_falhar(RuntimeError("falhou")), lambda: executadas.append(2), lambda: executadas.append(3)]
            )

        assert executadas == []

    def test_relanca_a_primeira_de_varias_excecoes(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=1)
        primeira = RuntimeError("primeira")

        with pytest.raises(RuntimeError) as capturado:
            executor.executar_todas([_falhar(primeira), _falhar(ValueError("segunda"))])

        assert capturado.value is primeira

    def test_a_falha_e_devolvida_sem_esperar_as_tarefas_em_andamento(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=2)
        liberar = threading.Event()
        iniciada = threading.Event()

        def lenta():
            iniciada.set()
            liberar.wait(timeout=5)

        def falhar_depois_de_iniciar_a_lenta():
            iniciada.wait(timeout=5)
            raise RuntimeError("falhou")

        try:
            inicio = time.monotonic()
            with pytest.raises(RuntimeError):
                executor.executar_todas([lenta, falhar_depois_de_iniciar_a_lenta])
            duracao = time.monotonic() - inicio
        finally:
            liberar.set()

        assert duracao < 2

    def test_o_teto_de_concorrencia_nunca_e_ultrapassado(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=3)
        contador = ContadorDeConcorrencia()

        resultados = executor.executar_todas([contador.tarefa(i) for i in range(12)])

        assert resultados == tuple(range(12))
        assert 1 < contador.maximo <= 3

    def test_o_teto_vale_entre_chamadas_simultaneas_de_executar_todas(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=3)
        contador = ContadorDeConcorrencia()
        resultados = []

        def pedir():
            resultados.append(executor.executar_todas([contador.tarefa(i) for i in range(6)]))

        pedidos = [threading.Thread(target=pedir) for _ in range(3)]
        for pedido in pedidos:
            pedido.start()
        for pedido in pedidos:
            pedido.join(timeout=10)

        assert len(resultados) == 3
        assert contador.maximo <= 3

    def test_uma_falha_nao_deixa_o_teto_preso_para_as_chamadas_seguintes(self):
        executor = ExecutorDeTarefasEmThreads(maximo_de_chamadas=1)
        with pytest.raises(RuntimeError):
            executor.executar_todas([_falhar(RuntimeError("falhou")), lambda: "x"])
        resultados = []

        chamada = threading.Thread(target=lambda: resultados.append(executor.executar_todas([lambda: "ok", lambda: "ok"])))
        chamada.start()
        chamada.join(timeout=5)

        assert resultados == [("ok", "ok")]

    def test_o_teto_padrao_e_de_6_chamadas(self):
        executor = ExecutorDeTarefasEmThreads()
        contador = ContadorDeConcorrencia()

        executor.executar_todas([contador.tarefa(i, duracao_s=0.03) for i in range(18)])

        assert 1 < contador.maximo <= 6

    @pytest.mark.parametrize("maximo", [0, -1, 1.5, "6", True])
    def test_teto_invalido_gera_erro_claro(self, maximo):
        with pytest.raises(ValueError, match="chamadas"):
            ExecutorDeTarefasEmThreads(maximo_de_chamadas=maximo)

    def test_le_o_teto_do_ambiente(self):
        executor = ExecutorDeTarefasEmThreads.do_ambiente({"JOBSYNC_MAX_CHAMADAS_IA": "2"})
        contador = ContadorDeConcorrencia()

        executor.executar_todas([contador.tarefa(i) for i in range(8)])

        assert contador.maximo == 2

    def test_sem_a_variavel_o_teto_do_ambiente_e_o_padrao(self):
        executor = ExecutorDeTarefasEmThreads.do_ambiente({})
        contador = ContadorDeConcorrencia()

        executor.executar_todas([contador.tarefa(i, duracao_s=0.03) for i in range(18)])

        assert 2 < contador.maximo <= 6

    @pytest.mark.parametrize("valor", ["0", "-2", "seis", "1.5"])
    def test_teto_invalido_no_ambiente_nomeia_a_variavel(self, valor):
        with pytest.raises(ValueError, match="JOBSYNC_MAX_CHAMADAS_IA"):
            ExecutorDeTarefasEmThreads.do_ambiente({"JOBSYNC_MAX_CHAMADAS_IA": valor})
