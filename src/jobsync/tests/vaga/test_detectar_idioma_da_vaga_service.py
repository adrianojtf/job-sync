import pytest

from jobsync.vaga.domain.idioma_detectado import IdiomaDetectado
from jobsync.vaga.service_layer.detectar_idioma_da_vaga import (
    DetectarIdiomaDaVaga,
    DetectarIdiomaDaVagaInputDto,
)


class DetectorFake:
    def __init__(self, resultado=None, erro=None):
        self.resultado = resultado
        self.erro = erro
        self.recebido = None

    def detectar(self, descricao_vaga):
        self.recebido = descricao_vaga
        if self.erro is not None:
            raise self.erro
        return self.resultado


class TestDetectarIdiomaDaVaga:
    def test_delega_ao_detector_e_devolve_o_resultado(self):
        esperado = IdiomaDetectado("en", 0.9, True)
        detector = DetectorFake(resultado=esperado)
        servico = DetectarIdiomaDaVaga(detector)

        resultado = servico.executar(DetectarIdiomaDaVagaInputDto("Backend engineer wanted."))

        assert resultado == esperado
        assert detector.recebido == "Backend engineer wanted."

    @pytest.mark.parametrize("descricao", ["", "   "])
    def test_rejeita_descricao_vazia(self, descricao):
        servico = DetectarIdiomaDaVaga(DetectorFake())

        with pytest.raises(ValueError, match="descrição da vaga"):
            servico.executar(DetectarIdiomaDaVagaInputDto(descricao))

    @pytest.mark.parametrize("erro", [RuntimeError("falha"), ValueError("resposta inválida")])
    def test_devolve_o_padrao_quando_o_detector_falha(self, erro):
        servico = DetectarIdiomaDaVaga(DetectorFake(erro=erro))

        resultado = servico.executar(DetectarIdiomaDaVagaInputDto("texto"))

        assert resultado == IdiomaDetectado.padrao()

    def test_devolve_o_padrao_sem_detector_configurado(self):
        servico = DetectarIdiomaDaVaga(None)

        resultado = servico.executar(DetectarIdiomaDaVagaInputDto("texto"))

        assert resultado == IdiomaDetectado.padrao()
