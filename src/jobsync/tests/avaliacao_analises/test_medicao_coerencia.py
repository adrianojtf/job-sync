from jobsync.curriculo.domain.avaliacao_coerencia import (
    AvaliacaoSecao,
    DimensaoCoerencia,
    SecaoParaAvaliacao,
    TipoSecaoAvaliada,
)
from jobsync.shared_kernel.domain.score_avaliacao import ResultadoDimensaoAvaliacao
from jobsync.tests.avaliacao_analises.gabarito_coerencia import CasoDeCoerencia, SecaoEsperada
from jobsync.tests.avaliacao_analises.medicao_coerencia import (
    ResultadoDeSecao,
    gerar_relatorio_de_coerencia,
    medir_coerencia,
    sugerir_limite,
)


class AvaliadorFake:
    """Devolve o score pré-definido por texto, em todas as dimensões da seção."""

    def __init__(self, scores_por_texto, confianca=0.9):
        self.scores_por_texto = scores_por_texto
        self.confianca = confianca
        self.recebidos = []

    def avaliar(self, secao: SecaoParaAvaliacao, base_do_perfil, descricao_vaga, termos_pessoais=()):
        self.recebidos.append((secao, base_do_perfil, descricao_vaga))
        score = self.scores_por_texto[secao.texto]
        return AvaliacaoSecao(
            tipo=secao.tipo,
            rotulo=secao.rotulo,
            dimensoes={
                dimensao: ResultadoDimensaoAvaliacao(score=score, nivel="x", confianca=self.confianca)
                for dimensao in secao.dimensoes
            },
        )


def _caso(*secoes):
    return CasoDeCoerencia(
        id="c1",
        descricao="d",
        base_do_perfil="Base.",
        descricao_vaga="Vaga.",
        secoes=tuple(secoes),
    )


def _secao(texto, sinalizar, tipo=TipoSecaoAvaliada.RESUMO):
    return SecaoEsperada(tipo=tipo, rotulo=f"Seção {texto}", texto=texto, sinalizar=sinalizar)


class TestMedirCoerencia:
    def test_avalia_cada_secao_com_a_base_e_a_vaga_do_caso(self):
        avaliador = AvaliadorFake({"a": 80, "b": 20})

        resultados = medir_coerencia(avaliador, [_caso(_secao("a", False), _secao("b", True))])

        assert [(r.caso, r.score, r.sinalizar_esperado) for r in resultados] == [
            ("c1", 80, False),
            ("c1", 20, True),
        ]
        assert all(base == "Base." and vaga == "Vaga." for _, base, vaga in avaliador.recebidos)

    def test_registra_se_o_dominio_sinalizou_com_o_limite_atual(self):
        resultados = medir_coerencia(AvaliadorFake({"a": 80, "b": 20}), [_caso(_secao("a", False), _secao("b", True))])

        assert [r.sinalizada for r in resultados] == [False, True]


def _resultado(score, sinalizar_esperado, confianca=0.9):
    return ResultadoDeSecao(
        caso="c1",
        rotulo="r",
        score=score,
        confianca=confianca,
        sinalizar_esperado=sinalizar_esperado,
        sinalizada=False,
    )


class TestSugerirLimite:
    def test_quando_os_scores_se_separam_sugere_o_ponto_medio(self):
        resultados = [_resultado(85, False), _resultado(70, False), _resultado(30, True), _resultado(40, True)]

        sugestao = sugerir_limite(resultados)

        assert sugestao.separa is True
        assert sugestao.limite == 55

    def test_quando_se_sobrepoem_informa_que_nao_separa(self):
        resultados = [_resultado(85, False), _resultado(50, False), _resultado(60, True)]

        sugestao = sugerir_limite(resultados)

        assert sugestao.separa is False
        assert sugestao.limite is None

    def test_sem_um_dos_grupos_nao_sugere(self):
        assert sugerir_limite([_resultado(85, False)]).separa is False


class TestRelatorio:
    def test_lista_cada_secao_e_a_sugestao_sem_texto_de_curriculo(self):
        resultados = [_resultado(85, False), _resultado(30, True)]

        relatorio = gerar_relatorio_de_coerencia(resultados, sugerir_limite(resultados))

        assert "85" in relatorio and "30" in relatorio
        assert "57" in relatorio
