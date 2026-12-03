import threading
from types import SimpleNamespace

import pytest

from jobsync.ats_score.adapters.avaliador_de_evidencia_jev_client import AvaliadorDeEvidenciaJevClient
from jobsync.ats_score.domain.avaliador_de_evidencia_port import PedidoDeEvidencia
from jobsync.shared_kernel.adapters.cliente_jev_client import RespostasJev, RespostaScoreJev
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)


def _requisito(nome):
    return RequisitoTecnico(
        nome,
        CategoriaRequisitoTecnico.HABILIDADE,
        TipoRequisitoTecnico.EXPLICITO,
        OrigemRequisitoTecnico.DESCRICAO_VAGA,
    )


def _score(pontuacao):
    legenda = {0: "nenhuma", 1: "citado", 2: "usado", 3: "resultados", 4: "dominio"}
    return RespostaScoreJev(
        pontuacao=pontuacao,
        probabilidades={nivel: 0.2 for nivel in legenda},
        confianca=0.8,
        legenda=legenda,
    )


class ClienteJevFake:
    def __init__(self, por_requisito=None, erro=None):
        self.por_requisito = por_requisito or {}
        self.erro = erro
        self.chamadas = []
        self._trava = threading.Lock()

    def avaliar(self, estado, *, scores=None, escolhas=None, nouls=None):
        with self._trava:
            self.chamadas.append((estado, scores, nouls))
        if self.erro is not None:
            raise self.erro
        chave = next(chave for chave in self.por_requisito if chave in nouls["comprova"].instrucoes)
        comprova, nivel = self.por_requisito[chave]
        return RespostasJev(scores={"profundidade": _score(nivel)}, escolhas={}, nouls={"comprova": comprova})


class TestAvaliadorDeEvidenciaJevClient:
    def test_uma_requisicao_por_requisito_com_as_duas_perguntas_sobre_os_trechos(self):
        cliente = ClienteJevFake({"filas": (0.9, 3)})
        avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=cliente)
        pedido = PedidoDeEvidencia(0, _requisito("processamento de filas"), ("Configurei filas RabbitMQ.", "Usei Kafka."))

        avaliador.avaliar((pedido,))

        estado, scores, nouls = cliente.chamadas[0]
        assert "Configurei filas RabbitMQ." in estado and "Usei Kafka." in estado
        assert set(scores) == {"profundidade"}
        assert set(nouls) == {"comprova"}
        assert "processamento de filas" in nouls["comprova"].instrucoes
        assert len(scores["profundidade"].criterios) == 5

    def test_traduz_as_respostas_para_o_dominio(self):
        cliente = ClienteJevFake({"filas": (0.9, 3.0), "cloud": (0.1, 0.0)})
        avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=cliente)
        pedidos = (
            PedidoDeEvidencia(2, _requisito("filas"), ("trecho a",)),
            PedidoDeEvidencia(5, _requisito("cloud"), ("trecho b",)),
        )

        respostas = avaliador.avaliar(pedidos)

        assert [(r.indice, r.comprova, r.nivel_de_uso) for r in respostas] == [(2, 0.9, 3), (5, 0.1, 0)]

    def test_arredonda_a_pontuacao_ordinal_para_o_nivel_de_uso(self):
        cliente = ClienteJevFake({"filas": (0.8, 2.6)})
        avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=cliente)

        respostas = avaliador.avaliar((PedidoDeEvidencia(0, _requisito("filas"), ("t",)),))

        assert respostas[0].nivel_de_uso == 3

    def test_sem_pedidos_nao_chama_o_jev(self):
        cliente = ClienteJevFake()

        assert AvaliadorDeEvidenciaJevClient(cliente_jev=cliente).avaliar(()) == ()
        assert cliente.chamadas == []

    def test_mantem_a_ordem_dos_pedidos_mesmo_com_chamadas_em_paralelo(self):
        nomes = [f"requisito{i}" for i in range(12)]
        cliente = ClienteJevFake({nome: (0.9, i % 5) for i, nome in enumerate(nomes)})
        avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=cliente)
        pedidos = tuple(PedidoDeEvidencia(i, _requisito(nome), ("t",)) for i, nome in enumerate(nomes))

        respostas = avaliador.avaliar(pedidos)

        assert [r.indice for r in respostas] == list(range(12))
        assert len(cliente.chamadas) == 12

    @pytest.mark.parametrize("erro", [RuntimeError("falha"), ValueError("resposta inválida")])
    def test_propaga_a_falha_do_jev(self, erro):
        avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=ClienteJevFake(erro=erro))

        with pytest.raises(type(erro)):
            avaliador.avaliar((PedidoDeEvidencia(0, _requisito("filas"), ("t",)),))


def test_mede_o_lote_de_evidencias_com_a_quantidade_de_pedidos(caplog):
    import logging

    cliente = ClienteJevFake({"Docker": (0.9, 3), "Kafka": (0.1, 0)})
    avaliador = AvaliadorDeEvidenciaJevClient(cliente_jev=cliente)
    pedidos = [
        PedidoDeEvidencia(0, _requisito("Docker"), ("trecho",)),
        PedidoDeEvidencia(1, _requisito("Kafka"), ("trecho",)),
    ]

    with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
        avaliador.avaliar(pedidos)

    mensagens = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao"]
    assert any(m.startswith("etapa=avaliar_evidencias ") and " pedidos=2 " in m for m in mensagens)
