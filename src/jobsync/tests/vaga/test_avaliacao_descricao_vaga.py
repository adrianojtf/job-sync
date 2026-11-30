from jobsync.shared_kernel.domain import ResultadoDimensaoAvaliacao
import pytest

from jobsync.vaga import AvaliacaoDescricaoVaga
from jobsync.vaga.domain.avaliacao_descricao_vaga import InformacaoDoAnuncio, InformacoesDoAnuncio


def test_avaliacao_descricao_vaga_calcula_media_das_quatro_dimensoes():
    avaliacao = AvaliacaoDescricaoVaga(
        completude=ResultadoDimensaoAvaliacao(50, "parcial", 0.8),
        clareza=ResultadoDimensaoAvaliacao(60, "parcial", 0.8),
        relevancia=ResultadoDimensaoAvaliacao(70, "adequado", 0.8),
        inclusao=ResultadoDimensaoAvaliacao(80, "bom", 0.8),
    )

    assert avaliacao.score == 65


def _dimensao(score):
    return ResultadoDimensaoAvaliacao(score, "x", 0.8)


def test_com_os_sinais_de_alerta_o_score_e_ponderado():
    avaliacao = AvaliacaoDescricaoVaga(
        completude=_dimensao(100),
        clareza=_dimensao(0),
        relevancia=_dimensao(0),
        inclusao=_dimensao(0),
        exigencias_proporcionais=_dimensao(100),
        descricao_especifica=_dimensao(100),
    )

    assert avaliacao.score == 40


def test_o_peso_dos_sinais_de_alerta_e_a_media_das_duas_dimensoes():
    avaliacao = AvaliacaoDescricaoVaga(
        completude=_dimensao(0),
        clareza=_dimensao(0),
        relevancia=_dimensao(0),
        inclusao=_dimensao(0),
        exigencias_proporcionais=_dimensao(100),
        descricao_especifica=_dimensao(0),
    )

    assert avaliacao.score == 5


def test_sem_os_sinais_de_alerta_mantem_a_media_das_quatro_dimensoes():
    avaliacao = AvaliacaoDescricaoVaga(
        completude=_dimensao(100),
        clareza=_dimensao(0),
        relevancia=_dimensao(0),
        inclusao=_dimensao(0),
    )

    assert avaliacao.score == 25
    assert avaliacao.informacoes is None


def test_so_um_dos_sinais_de_alerta_nao_muda_a_media_das_quatro_dimensoes():
    avaliacao = AvaliacaoDescricaoVaga(
        completude=_dimensao(100),
        clareza=_dimensao(0),
        relevancia=_dimensao(0),
        inclusao=_dimensao(0),
        exigencias_proporcionais=_dimensao(100),
    )

    assert avaliacao.score == 25


class TestInformacaoDoAnuncio:
    def test_a_certeza_fica_entre_zero_e_um(self):
        with pytest.raises(ValueError, match="certeza"):
            InformacaoDoAnuncio(informada=True, certeza=1.5)

    def test_guarda_as_tres_informacoes(self):
        informacoes = InformacoesDoAnuncio(
            senioridade=InformacaoDoAnuncio(True, 0.9),
            modalidade=InformacaoDoAnuncio(False, 0.1),
            tipo_de_contrato=InformacaoDoAnuncio(True, 0.8),
        )

        assert informacoes.senioridade.informada is True
        assert informacoes.modalidade.informada is False
