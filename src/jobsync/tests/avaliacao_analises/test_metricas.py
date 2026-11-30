from jobsync.tests.avaliacao_analises.gabarito import RequisitoEsperado
from jobsync.tests.avaliacao_analises.metricas import (
    CalculadorDeConcordancia,
    CalculadorDeConsistencia,
    CalculadorDeErrosDeCasamento,
    normalizar_nome,
    variacao_da_nota,
)


def _esperado(nome, importancia="OBRIGATORIO", situacao=None):
    return RequisitoEsperado(nome=nome, importancia=importancia, situacao_no_curriculo_base=situacao)


class TestNormalizarNome:
    def test_ignora_caixa_acento_e_espacos(self):
        assert normalizar_nome("  Orientação a Objetos ") == "orientacao a objetos"


class TestCalculadorDeConcordancia:
    def test_conta_as_importancias_iguais(self):
        esperados = (_esperado("Java"), _esperado("Docker", "DESEJAVEL"), _esperado("Go", "ESPERADO"))
        obtidas = {"java": "OBRIGATORIO", "Docker": "ESPERADO", "GO": "ESPERADO"}

        resultado = CalculadorDeConcordancia().calcular(esperados, obtidas)

        assert resultado.comparaveis == 3
        assert resultado.iguais == 2
        assert resultado.percentual == 66.7

    def test_separa_os_requisitos_nao_extraidos(self):
        esperados = (_esperado("Java"), _esperado("Kafka"))

        resultado = CalculadorDeConcordancia().calcular(esperados, {"Java": "OBRIGATORIO"})

        assert resultado.nao_encontrados == ("Kafka",)
        assert resultado.comparaveis == 1

    def test_sem_importancia_extraida_nao_ha_percentual(self):
        esperados = (_esperado("Java"),)

        resultado = CalculadorDeConcordancia().calcular(esperados, {"Java": None})

        assert resultado.comparaveis == 0
        assert resultado.percentual is None


class TestCalculadorDeErrosDeCasamento:
    def test_aponta_falso_positivo_quando_o_gabarito_diz_ausente(self):
        esperados = (_esperado("Git", situacao="AUSENTE"),)

        erros = CalculadorDeErrosDeCasamento().calcular(esperados, {"Git": "COBERTO_COM_EVIDENCIA"})

        assert erros.falsos_positivos == ("Git",)
        assert erros.falsos_negativos == ()

    def test_aponta_falso_negativo_quando_o_gabarito_diz_coberto_ou_proximo(self):
        esperados = (
            _esperado("REST APIs", situacao="APENAS_CITADO"),
            _esperado("DDD", situacao="ADJACENTE"),
            _esperado("Java 11", situacao="PARCIAL"),
        )
        obtidas = {"REST APIs": "AUSENTE", "DDD": "AUSENTE", "Java 11": "AUSENTE"}

        erros = CalculadorDeErrosDeCasamento().calcular(esperados, obtidas)

        assert erros.falsos_negativos == ("REST APIs", "DDD", "Java 11")

    def test_ignora_situacao_incerta_e_requisito_sem_resultado(self):
        esperados = (_esperado("Inglês", situacao="INCERTO"), _esperado("Kafka", situacao="AUSENTE"))

        erros = CalculadorDeErrosDeCasamento().calcular(esperados, {"Inglês": "AUSENTE"})

        assert erros.falsos_positivos == ()
        assert erros.falsos_negativos == ()


class TestCoberturaPorGrupo:
    def test_requisito_de_grupo_coberto_por_equivalente_nao_e_falso_positivo(self):
        esperados = (
            RequisitoEsperado("Kafka", "OBRIGATORIO", situacao_no_curriculo_base="AUSENTE", grupo="mensageria"),
            _esperado("Git", situacao="AUSENTE"),
        )
        obtidas = {"Kafka": "COBERTO_COM_EVIDENCIA", "Git": "COBERTO_COM_EVIDENCIA"}

        erros = CalculadorDeErrosDeCasamento().calcular(esperados, obtidas)

        assert erros.falsos_positivos == ("Git",)
        assert erros.cobertos_por_grupo == ("Kafka",)


class TestCalculadorDeConsistencia:
    def test_execucoes_identicas_sao_totalmente_consistentes(self):
        execucoes = ({"Java": "COBERTO_COM_EVIDENCIA"}, {"Java": "COBERTO_COM_EVIDENCIA"})

        assert CalculadorDeConsistencia().calcular(execucoes) == 100.0

    def test_mede_a_fracao_de_requisitos_estaveis(self):
        execucoes = (
            {"Java": "COBERTO_COM_EVIDENCIA", "Go": "AUSENTE"},
            {"Java": "COBERTO_COM_EVIDENCIA", "Go": "INCERTO"},
        )

        assert CalculadorDeConsistencia().calcular(execucoes) == 50.0

    def test_uma_execucao_nao_permite_medir_consistencia(self):
        assert CalculadorDeConsistencia().calcular(({"Java": "AUSENTE"},)) is None


class TestVariacaoDaNota:
    def test_calcula_a_diferenca_para_a_nota_atual(self):
        assert variacao_da_nota(40, 55) == 15

    def test_nota_nula_nao_tem_variacao(self):
        assert variacao_da_nota(40, None) is None
