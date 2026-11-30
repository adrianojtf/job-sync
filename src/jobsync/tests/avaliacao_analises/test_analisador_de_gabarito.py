from jobsync.tests.avaliacao_analises.analisador_de_gabarito import AnalisadorDeGabarito
from jobsync.tests.avaliacao_analises.gabarito import Gabarito, RequisitoEsperado
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    ProfundidadeExigida,
    Senioridade,
    TipoRequisitoTecnico,
)


def _gabarito(*requisitos, senioridade=None):
    return Gabarito("900", "pt", "independente", 50, tuple(requisitos), senioridade=senioridade)


class TestAnalisadorDeGabarito:
    def test_reconstroi_a_analise_com_a_importancia_do_gabarito(self):
        gabarito = _gabarito(
            RequisitoEsperado("Java", "OBRIGATORIO", profundidade="SOLIDO", anos_minimos=5, grupo="linguagem"),
            senioridade="SENIOR",
        )

        analise = AnalisadorDeGabarito([gabarito]).analisar("900")

        requisito = analise.requisitos[0]
        assert requisito.importancia == ImportanciaRequisito.OBRIGATORIO
        assert requisito.importancia_incerta is False
        assert requisito.profundidade == ProfundidadeExigida.SOLIDO
        assert requisito.anos_minimos == 5
        assert requisito.grupo == "linguagem"
        assert analise.senioridade == Senioridade.SENIOR

    def test_usa_categoria_e_tipo_do_gabarito_e_padroes_quando_ausentes(self):
        gabarito = _gabarito(
            RequisitoEsperado("Inglês", "ESPERADO", categoria="IDIOMA", tipo="IMPLICITO"),
            RequisitoEsperado("Kafka", "DESEJAVEL"),
        )

        analise = AnalisadorDeGabarito([gabarito]).analisar("900")

        assert analise.requisitos[0].categoria == CategoriaRequisitoTecnico.IDIOMA
        assert analise.requisitos[0].tipo == TipoRequisitoTecnico.IMPLICITO
        assert analise.requisitos[1].categoria == CategoriaRequisitoTecnico.TECNOLOGIA
        assert analise.requisitos[1].tipo == TipoRequisitoTecnico.EXPLICITO

    def test_leva_versao_barreira_grupo_aberto_e_descritivo(self):
        gabarito = _gabarito(
            RequisitoEsperado(
                "Java 11", "OBRIGATORIO", versao="11", versao_ou_superior=True, barreira=True,
                grupo_aberto=True, descritivo=True,
            )
        )

        requisito = AnalisadorDeGabarito([gabarito]).analisar("900").requisitos[0]

        assert requisito.versao.valor == "11" and requisito.versao.ou_superior is True
        assert requisito.barreira is True
        assert requisito.grupo_aberto is True
        assert requisito.descritivo is True

    def test_caso_desconhecido_e_rejeitado(self):
        import pytest

        with pytest.raises(KeyError):
            AnalisadorDeGabarito([_gabarito(RequisitoEsperado("Java", "OBRIGATORIO"))]).analisar("999")
