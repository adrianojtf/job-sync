import pytest

from jobsync.vaga.domain.idioma_detectado import IDIOMA_PADRAO, IdiomaDetectado


class TestIdiomaDetectado:
    def test_aceita_os_idiomas_suportados(self):
        detectado = IdiomaDetectado(idioma="en", confianca=0.93, detectado=True)

        assert detectado.idioma == "en"
        assert detectado.detectado is True

    def test_rejeita_idioma_nao_suportado(self):
        with pytest.raises(ValueError, match="idioma"):
            IdiomaDetectado(idioma="fr", confianca=0.9, detectado=True)

    @pytest.mark.parametrize("confianca", [-0.1, 1.1])
    def test_rejeita_confianca_fora_do_intervalo(self, confianca):
        with pytest.raises(ValueError, match="confiança"):
            IdiomaDetectado(idioma="pt", confianca=confianca, detectado=True)

    def test_o_padrao_e_portugues_e_nao_conta_como_detectado(self):
        padrao = IdiomaDetectado.padrao()

        assert padrao.idioma == IDIOMA_PADRAO == "pt"
        assert padrao.detectado is False
        assert padrao.confianca == 0.0

    def test_o_padrao_guarda_a_confianca_informada(self):
        assert IdiomaDetectado.padrao(0.4).confianca == 0.4
