from datetime import date

from jobsync.ats_score.domain.calcular_ats_score_service import CalcularAtsScore
from jobsync.tests.avaliacao_analises.gabarito import Gabarito, RequisitoEsperado
from jobsync.tests.avaliacao_analises.medidor import Medidor
from jobsync.tests.avaliacao_analises.relatorio import gerar_relatorio
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)


class AnalisadorFake:
    def __init__(self, nomes):
        self.nomes = nomes
        self.chamadas = 0

    def analisar(self, descricao_vaga):
        self.chamadas += 1
        requisitos = tuple(
            RequisitoTecnico(
                nome,
                CategoriaRequisitoTecnico.TECNOLOGIA,
                TipoRequisitoTecnico.EXPLICITO,
                OrigemRequisitoTecnico.DESCRICAO_VAGA,
            )
            for nome in self.nomes
        )
        return AnaliseVaga(requisitos=requisitos, ambiguidade=(), texto_original=descricao_vaga)


class FonteFake:
    def descricao_da_vaga(self, caso):
        return "descricao sintetica da vaga"

    def texto_do_curriculo(self, caso):
        return "Experiência com Java e JavaScript em sistemas distribuídos."


def _gabarito(status="independente"):
    return Gabarito(
        caso="900",
        idioma="pt",
        status_anotacao=status,
        nota_atual=50,
        requisitos=(
            RequisitoEsperado("Java", "OBRIGATORIO", "COBERTO_COM_EVIDENCIA"),
            RequisitoEsperado("Python", "OBRIGATORIO", "AUSENTE"),
            RequisitoEsperado("Kafka", "ESPERADO", "AUSENTE"),
        ),
    )


class TestMedidor:
    def test_mede_a_nota_e_os_erros_de_casamento_da_analise_atual(self):
        medidor = Medidor(AnalisadorFake(["Java", "Python", "Kafka"]), CalcularAtsScore(), FonteFake())

        resultado = medidor.medir(_gabarito())

        assert resultado.nota_nova == 33
        assert resultado.variacao_da_nota == -17
        assert resultado.requisitos_extraidos == 3
        assert resultado.erros.falsos_positivos == ()

    def test_sem_importancia_extraida_a_concordancia_fica_indisponivel(self):
        medidor = Medidor(AnalisadorFake(["Java"]), CalcularAtsScore(), FonteFake())

        resultado = medidor.medir(_gabarito())

        assert resultado.concordancia.percentual is None

    def test_repete_a_analise_para_medir_a_consistencia(self):
        analisador = AnalisadorFake(["Java", "Python"])
        medidor = Medidor(analisador, CalcularAtsScore(), FonteFake())

        resultado = medidor.medir(_gabarito(), execucoes=3)

        assert analisador.chamadas == 3
        assert resultado.consistencia == 100.0

    def test_importancia_incerta_nao_conta_como_importancia_extraida(self):
        medidor = Medidor(AnalisadorFake(["Java"]), CalcularAtsScore(), FonteFake())
        gabarito = Gabarito(
            "902", "pt", "independente", 50, (RequisitoEsperado("Java", "ESPERADO", "COBERTO_COM_EVIDENCIA"),)
        )

        resultado = medidor.medir(gabarito)

        assert resultado.concordancia.comparaveis == 0

    def test_importancia_certa_entra_na_concordancia(self):
        class AnalisadorComImportancia(AnalisadorFake):
            def analisar(self, descricao_vaga):
                analise = super().analisar(descricao_vaga)
                requisito = RequisitoTecnico(
                    "Java",
                    CategoriaRequisitoTecnico.TECNOLOGIA,
                    TipoRequisitoTecnico.EXPLICITO,
                    OrigemRequisitoTecnico.DESCRICAO_VAGA,
                    importancia=ImportanciaRequisito.OBRIGATORIO,
                    importancia_incerta=False,
                )
                return AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original=descricao_vaga)

        gabarito = Gabarito(
            "903", "pt", "independente", 50, (RequisitoEsperado("Java", "OBRIGATORIO", "COBERTO_COM_EVIDENCIA"),)
        )
        medidor = Medidor(AnalisadorComImportancia(["Java"]), CalcularAtsScore(), FonteFake())

        resultado = medidor.medir(gabarito)

        assert resultado.concordancia.percentual == 100.0

    def test_registra_se_o_caso_entra_na_concordancia(self):
        medidor = Medidor(AnalisadorFake(["Java"]), CalcularAtsScore(), FonteFake())

        resultado = medidor.medir(_gabarito("delegada"))

        assert resultado.entra_na_concordancia is False

    def test_palavra_contida_em_outra_nao_gera_mais_falso_positivo(self):
        gabarito = Gabarito(
            caso="901",
            idioma="pt",
            status_anotacao="independente",
            nota_atual=0,
            requisitos=(RequisitoEsperado("Java", "OBRIGATORIO", "AUSENTE"),),
        )

        class FonteSoJavaScript(FonteFake):
            def texto_do_curriculo(self, caso):
                return "Desenvolvimento em JavaScript"

        medidor = Medidor(AnalisadorFake(["Java"]), CalcularAtsScore(), FonteSoJavaScript())

        resultado = medidor.medir(gabarito)

        assert resultado.erros.falsos_positivos == ()
        assert resultado.nota_nova == 0


class TestGerarRelatorio:
    def test_gera_tabela_por_caso_e_concordancia_agregada(self):
        medidor = Medidor(AnalisadorFake(["Java", "Python"]), CalcularAtsScore(), FonteFake())
        resultados = (medidor.medir(_gabarito()),)

        relatorio = gerar_relatorio(resultados, date(2026, 11, 30))

        assert "# Medição das análises de vaga — 2026-11-30" in relatorio
        assert "| 900 | independente | 50 |" in relatorio
        assert "Sem importância extraída nos casos independentes" in relatorio

    def test_o_relatorio_nao_inclui_texto_da_vaga_nem_do_curriculo(self):
        medidor = Medidor(AnalisadorFake(["Java"]), CalcularAtsScore(), FonteFake())
        resultados = (medidor.medir(_gabarito()),)

        relatorio = gerar_relatorio(resultados, date(2026, 11, 30))

        assert "descricao sintetica da vaga" not in relatorio
        assert "sistemas distribuídos" not in relatorio
