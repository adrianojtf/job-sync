from datetime import date

from jobsync.tests.avaliacao_analises.gabarito import Gabarito, RequisitoEsperado
from jobsync.tests.avaliacao_analises.medicao_deterministica import FonteFixa, medir_deterministico
from jobsync.tests.avaliacao_analises.relatorio import gerar_relatorio

CURRICULO = """\
Languages: Java 17, Python
Frameworks: Spring Boot
Databases: MySQL, PostgreSQL
Acme Jan 2019 - Dec 2024
Software Engineer
"""


def _gabarito(caso="900", nota_atual=30):
    return Gabarito(
        caso=caso,
        idioma="en",
        status_anotacao="independente",
        nota_atual=nota_atual,
        requisitos=(
            RequisitoEsperado("Java", "OBRIGATORIO", "COBERTO_COM_EVIDENCIA", anos_minimos=5),
            RequisitoEsperado("Postgres", "OBRIGATORIO", "APENAS_CITADO"),
            RequisitoEsperado("Kafka", "ESPERADO", "AUSENTE"),
        ),
    )


class TestFonteFixa:
    def test_a_descricao_e_o_proprio_identificador_do_caso(self):
        fonte = FonteFixa("texto do currículo")

        assert fonte.descricao_da_vaga("003") == "003"
        assert fonte.texto_do_curriculo("003") == "texto do currículo"


class TestMedirDeterministico:
    def test_mede_a_nota_nova_com_casamento_anos_e_nota(self):
        resultados = medir_deterministico((_gabarito(),), CURRICULO, date(2026, 11, 30))

        resultado = resultados[0]
        assert resultado.nota_atual == 30
        assert resultado.nota_nova == 78
        assert resultado.variacao_da_nota == 48
        assert resultado.erros.falsos_positivos == ()
        assert resultado.erros.falsos_negativos == ()

    def test_nao_mede_concordancia_porque_a_importancia_vem_do_gabarito(self):
        resultado = medir_deterministico((_gabarito(),), CURRICULO, date(2026, 11, 30))[0]

        assert resultado.concordancia.comparaveis == 0
        assert resultado.concordancia.percentual is None

    def test_mede_todos_os_casos_na_ordem(self):
        resultados = medir_deterministico((_gabarito("001"), _gabarito("002")), CURRICULO, date(2026, 11, 30))

        assert [r.caso for r in resultados] == ["001", "002"]

    def test_o_relatorio_traz_a_observacao_da_medicao_sem_jev(self):
        resultados = medir_deterministico((_gabarito(),), CURRICULO, date(2026, 11, 30))

        relatorio = gerar_relatorio(
            resultados, date(2026, 11, 30), observacao="Medição determinística: sem GPT nem Jev."
        )

        assert "Medição determinística: sem GPT nem Jev." in relatorio
        assert "n/d" in relatorio
