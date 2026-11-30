import pytest

from jobsync.shared_kernel.adapters.cliente_jev_client import RespostaEscolhaJev
from jobsync.vaga.adapters.classificador_de_importancia_jev_client import (
    ClassificadorDeImportanciaJevClient,
)
from jobsync.vaga.domain.analise_vaga import ImportanciaRequisito
from jobsync.vaga.domain.classificador_de_importancia_port import PedidoDeImportancia


class ClienteJevFake:
    def __init__(self, escolhas, confianca=0.9, erro=None):
        self.escolhas = escolhas
        self.confianca = confianca
        self.erro = erro
        self.estado = None
        self.perguntas = None

    def avaliar_escolhas(self, estado, perguntas):
        self.estado = estado
        self.perguntas = perguntas
        if self.erro is not None:
            raise self.erro
        opcoes = ("obrigatorio", "esperado", "desejavel", "contexto")
        return {
            nome: RespostaEscolhaJev(
                escolha=self.escolhas[nome],
                probabilidades={opcao: 0.1 for opcao in opcoes},
                confianca=self.confianca,
            )
            for nome in perguntas
        }


class TestClassificadorDeImportanciaJevClient:
    def test_faz_uma_pergunta_por_requisito_sobre_o_mesmo_texto_da_vaga(self):
        cliente = ClienteJevFake({"r0": "obrigatorio", "r1": "desejavel"})
        classificador = ClassificadorDeImportanciaJevClient(cliente_jev=cliente)
        pedidos = (PedidoDeImportancia("r0", "Java"), PedidoDeImportancia("r1", "Kotlin"))

        classificador.classificar("Texto da vaga.", pedidos)

        assert cliente.estado == "Texto da vaga."
        assert set(cliente.perguntas) == {"r0", "r1"}
        assert "Java" in cliente.perguntas["r0"].instrucoes
        assert set(cliente.perguntas["r0"].criterios) == {"obrigatorio", "esperado", "desejavel", "contexto"}

    def test_traduz_as_escolhas_e_a_confianca(self):
        cliente = ClienteJevFake({"r0": "obrigatorio", "r1": "contexto"}, confianca=0.81)
        classificador = ClassificadorDeImportanciaJevClient(cliente_jev=cliente)
        pedidos = (PedidoDeImportancia("r0", "Java"), PedidoDeImportancia("r1", "Empresa líder"))

        resultado = classificador.classificar("Texto.", pedidos)

        assert resultado["r0"].importancia == ImportanciaRequisito.OBRIGATORIO
        assert resultado["r1"].importancia == ImportanciaRequisito.CONTEXTO
        assert resultado["r0"].confianca == 0.81

    def test_sem_pedidos_nao_chama_o_jev(self):
        cliente = ClienteJevFake({})
        classificador = ClassificadorDeImportanciaJevClient(cliente_jev=cliente)

        resultado = classificador.classificar("Texto.", ())

        assert resultado == {}
        assert cliente.perguntas is None

    def test_propaga_a_falha_do_jev(self):
        cliente = ClienteJevFake({}, erro=RuntimeError("falha"))
        classificador = ClassificadorDeImportanciaJevClient(cliente_jev=cliente)

        with pytest.raises(RuntimeError):
            classificador.classificar("Texto.", (PedidoDeImportancia("r0", "Java"),))
