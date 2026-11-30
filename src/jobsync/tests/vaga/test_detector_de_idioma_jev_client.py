from jobsync.shared_kernel.adapters.cliente_jev_client import RespostaEscolhaJev
from jobsync.vaga.adapters.detector_de_idioma_jev_client import (
    TAMANHO_DA_AMOSTRA,
    DetectorDeIdiomaJevClient,
)


class ClienteJevFake:
    def __init__(self, escolha="en", confianca=0.93, erro=None):
        self.escolha = escolha
        self.confianca = confianca
        self.erro = erro
        self.estado = None
        self.perguntas = None

    def avaliar_escolhas(self, estado, perguntas):
        self.estado = estado
        self.perguntas = perguntas
        if self.erro is not None:
            raise self.erro
        return {
            "idioma": RespostaEscolhaJev(
                escolha=self.escolha,
                probabilidades={"pt": 0.03, "en": 0.94, "outro": 0.03},
                confianca=self.confianca,
            )
        }


class TestDetectorDeIdiomaJevClient:
    def test_detecta_ingles_com_confianca_suficiente(self):
        detector = DetectorDeIdiomaJevClient(cliente_jev=ClienteJevFake("en", 0.93))

        resultado = detector.detectar("We are looking for a backend engineer.")

        assert resultado.idioma == "en"
        assert resultado.detectado is True
        assert resultado.confianca == 0.93

    def test_detecta_portugues(self):
        detector = DetectorDeIdiomaJevClient(cliente_jev=ClienteJevFake("pt", 0.88))

        resultado = detector.detectar("Buscamos pessoa desenvolvedora backend.")

        assert resultado.idioma == "pt"
        assert resultado.detectado is True

    def test_cai_no_padrao_quando_a_confianca_e_baixa(self):
        detector = DetectorDeIdiomaJevClient(cliente_jev=ClienteJevFake("en", 0.4))

        resultado = detector.detectar("texto ambíguo")

        assert resultado.idioma == "pt"
        assert resultado.detectado is False
        assert resultado.confianca == 0.4

    def test_cai_no_padrao_quando_o_idioma_e_outro(self):
        detector = DetectorDeIdiomaJevClient(cliente_jev=ClienteJevFake("outro", 0.95))

        resultado = detector.detectar("Buscamos desarrollador backend.")

        assert resultado.idioma == "pt"
        assert resultado.detectado is False

    def test_envia_so_o_inicio_do_texto(self):
        cliente = ClienteJevFake()
        detector = DetectorDeIdiomaJevClient(cliente_jev=cliente)

        detector.detectar("a" * (TAMANHO_DA_AMOSTRA + 500))

        assert len(cliente.estado) == TAMANHO_DA_AMOSTRA

    def test_pergunta_oferece_portugues_ingles_e_outro(self):
        cliente = ClienteJevFake()
        detector = DetectorDeIdiomaJevClient(cliente_jev=cliente)

        detector.detectar("texto")

        assert set(cliente.perguntas["idioma"].criterios) == {"pt", "en", "outro"}

    def test_limiar_de_confianca_e_configuravel(self):
        detector = DetectorDeIdiomaJevClient(cliente_jev=ClienteJevFake("en", 0.7), limiar_de_confianca=0.9)

        resultado = detector.detectar("texto")

        assert resultado.detectado is False
