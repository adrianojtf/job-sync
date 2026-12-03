import pytest

from jobsync.curriculo.domain.avaliacao_coerencia import (
    ACAO_SEM_CORRESPONDENCIA,
    CONFIANCA_MINIMA,
    LIMITE_DE_ATENCAO,
    AvaliacaoCoerencia,
    AvaliacaoSecao,
    DimensaoCoerencia,
    SecaoParaAvaliacao,
    TipoSecaoAvaliada,
    acao_sugerida,
    casar_experiencia,
)
from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.shared_kernel.domain import ResultadoDimensaoAvaliacao


def _resultado(score: int, confianca: float = 0.9) -> ResultadoDimensaoAvaliacao:
    return ResultadoDimensaoAvaliacao(score=score, nivel="parcial", confianca=confianca)


def _secao_de_resumo(
    fidelidade: ResultadoDimensaoAvaliacao,
    aderencia: ResultadoDimensaoAvaliacao,
) -> AvaliacaoSecao:
    return AvaliacaoSecao(
        tipo=TipoSecaoAvaliada.RESUMO,
        rotulo="Resumo",
        dimensoes={
            DimensaoCoerencia.FIDELIDADE_PERFIL: fidelidade,
            DimensaoCoerencia.ADERENCIA_VAGA: aderencia,
        },
    )


def _secao_de_experiencia(
    fidelidade: ResultadoDimensaoAvaliacao | None,
    plausibilidade: ResultadoDimensaoAvaliacao,
    aderencia: ResultadoDimensaoAvaliacao,
    sem_correspondencia_no_perfil: bool = False,
) -> AvaliacaoSecao:
    dimensoes = {
        DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS: plausibilidade,
        DimensaoCoerencia.ADERENCIA_VAGA: aderencia,
    }
    if fidelidade is not None:
        dimensoes[DimensaoCoerencia.FIDELIDADE_PERFIL] = fidelidade
    return AvaliacaoSecao(
        tipo=TipoSecaoAvaliada.EXPERIENCIA,
        rotulo="Experiência: Dev Python na Acme",
        dimensoes=dimensoes,
        sem_correspondencia_no_perfil=sem_correspondencia_no_perfil,
    )


class TestSecaoParaAvaliacao:
    @pytest.mark.parametrize(
        "tipo, esperadas",
        [
            (
                TipoSecaoAvaliada.RESUMO,
                (DimensaoCoerencia.FIDELIDADE_PERFIL, DimensaoCoerencia.ADERENCIA_VAGA),
            ),
            (
                TipoSecaoAvaliada.EXPERIENCIA,
                (
                    DimensaoCoerencia.FIDELIDADE_PERFIL,
                    DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS,
                    DimensaoCoerencia.ADERENCIA_VAGA,
                ),
            ),
            (
                TipoSecaoAvaliada.COMPETENCIAS,
                (DimensaoCoerencia.FIDELIDADE_PERFIL, DimensaoCoerencia.ADERENCIA_VAGA),
            ),
            (
                TipoSecaoAvaliada.RASCUNHO_INTEIRO,
                (DimensaoCoerencia.COERENCIA_INTERNA, DimensaoCoerencia.CONSISTENCIA_IDIOMA),
            ),
        ],
    )
    def test_traz_as_dimensoes_que_cabem_ao_tipo_da_secao(self, tipo, esperadas):
        secao = SecaoParaAvaliacao(tipo=tipo, rotulo="Seção", texto="Texto da seção")

        assert secao.dimensoes == esperadas

    def test_a_dimensao_de_cada_tipo_segue_a_matriz_da_tech_spec(self):
        secoes = [
            SecaoParaAvaliacao(tipo=tipo, rotulo="Seção", texto="Texto")
            for tipo in TipoSecaoAvaliada
        ]

        plausibilidade = [s.tipo for s in secoes if DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS in s.dimensoes]
        interna = [s.tipo for s in secoes if DimensaoCoerencia.COERENCIA_INTERNA in s.dimensoes]
        fidelidade = [s.tipo for s in secoes if DimensaoCoerencia.FIDELIDADE_PERFIL in s.dimensoes]

        assert plausibilidade == [TipoSecaoAvaliada.EXPERIENCIA]
        assert interna == [TipoSecaoAvaliada.RASCUNHO_INTEIRO]
        assert TipoSecaoAvaliada.RASCUNHO_INTEIRO not in fidelidade

    @pytest.mark.parametrize("texto", ["", "   ", "\n"])
    def test_recusa_texto_em_branco(self, texto):
        with pytest.raises(ValueError, match="texto"):
            SecaoParaAvaliacao(tipo=TipoSecaoAvaliada.RESUMO, rotulo="Resumo", texto=texto)

    def test_recusa_rotulo_em_branco(self):
        with pytest.raises(ValueError, match="rótulo"):
            SecaoParaAvaliacao(tipo=TipoSecaoAvaliada.RESUMO, rotulo="  ", texto="Texto")


class TestAvaliacaoSecao:
    def test_o_score_e_a_media_arredondada_das_dimensoes(self):
        secao = _secao_de_resumo(_resultado(50), _resultado(71))

        assert secao.score == 60

    def test_secao_com_score_igual_ao_limite_nao_e_sinalizada(self):
        secao = _secao_de_resumo(_resultado(LIMITE_DE_ATENCAO), _resultado(LIMITE_DE_ATENCAO))

        assert secao.sinalizada is False

    def test_secao_com_score_um_ponto_abaixo_do_limite_e_sinalizada(self):
        secao = _secao_de_resumo(_resultado(LIMITE_DE_ATENCAO - 1), _resultado(LIMITE_DE_ATENCAO - 1))

        assert secao.sinalizada is True

    def test_confianca_igual_ao_minimo_nao_sinaliza(self):
        secao = _secao_de_resumo(
            _resultado(90, confianca=CONFIANCA_MINIMA), _resultado(90, confianca=CONFIANCA_MINIMA)
        )

        assert secao.sinalizada is False

    def test_confianca_abaixo_do_minimo_em_uma_dimensao_sinaliza_mesmo_com_score_alto(self):
        secao = _secao_de_resumo(_resultado(95, confianca=CONFIANCA_MINIMA - 0.01), _resultado(95))

        assert secao.sinalizada is True

    def test_secao_boa_nao_tem_acoes_sugeridas(self):
        secao = _secao_de_resumo(_resultado(90), _resultado(85))

        assert secao.acoes_sugeridas == ()

    def test_as_acoes_sugeridas_cobrem_so_as_dimensoes_fracas(self):
        secao = _secao_de_resumo(_resultado(20), _resultado(90))

        assert secao.acoes_sugeridas == (acao_sugerida(DimensaoCoerencia.FIDELIDADE_PERFIL),)

    def test_dimensao_com_confianca_baixa_gera_acao_mesmo_com_score_alto(self):
        secao = _secao_de_resumo(_resultado(95), _resultado(95, confianca=0.1))

        assert secao.acoes_sugeridas == (acao_sugerida(DimensaoCoerencia.ADERENCIA_VAGA),)

    def test_as_acoes_seguem_a_ordem_da_matriz(self):
        secao = _secao_de_experiencia(_resultado(10), _resultado(10), _resultado(10))

        assert secao.acoes_sugeridas == (
            acao_sugerida(DimensaoCoerencia.FIDELIDADE_PERFIL),
            acao_sugerida(DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS),
            acao_sugerida(DimensaoCoerencia.ADERENCIA_VAGA),
        )

    def test_sem_correspondencia_no_perfil_sinaliza_e_explica_com_texto_proprio(self):
        secao = _secao_de_experiencia(
            None, _resultado(90), _resultado(90), sem_correspondencia_no_perfil=True
        )

        assert secao.sinalizada is True
        assert secao.acoes_sugeridas == (ACAO_SEM_CORRESPONDENCIA,)

    def test_sem_correspondencia_calcula_o_score_so_com_as_dimensoes_avaliadas(self):
        secao = _secao_de_experiencia(
            None, _resultado(80), _resultado(60), sem_correspondencia_no_perfil=True
        )

        assert secao.score == 70

    def test_sem_correspondencia_e_dimensao_fraca_somam_as_acoes(self):
        secao = _secao_de_experiencia(
            None, _resultado(10), _resultado(90), sem_correspondencia_no_perfil=True
        )

        assert secao.acoes_sugeridas == (
            ACAO_SEM_CORRESPONDENCIA,
            acao_sugerida(DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS),
        )

    def test_recusa_dimensao_que_nao_cabe_ao_tipo_da_secao(self):
        with pytest.raises(ValueError, match="dimensões"):
            AvaliacaoSecao(
                tipo=TipoSecaoAvaliada.RESUMO,
                rotulo="Resumo",
                dimensoes={
                    DimensaoCoerencia.FIDELIDADE_PERFIL: _resultado(80),
                    DimensaoCoerencia.ADERENCIA_VAGA: _resultado(80),
                    DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS: _resultado(80),
                },
            )

    def test_recusa_secao_sem_todas_as_dimensoes_do_tipo(self):
        with pytest.raises(ValueError, match="dimensões"):
            AvaliacaoSecao(
                tipo=TipoSecaoAvaliada.RESUMO,
                rotulo="Resumo",
                dimensoes={DimensaoCoerencia.FIDELIDADE_PERFIL: _resultado(80)},
            )

    def test_recusa_fidelidade_quando_nao_ha_correspondencia_no_perfil(self):
        with pytest.raises(ValueError, match="dimensões"):
            _secao_de_experiencia(
                _resultado(80), _resultado(80), _resultado(80), sem_correspondencia_no_perfil=True
            )

    def test_recusa_sem_correspondencia_fora_de_experiencia(self):
        with pytest.raises(ValueError, match="experiência"):
            AvaliacaoSecao(
                tipo=TipoSecaoAvaliada.RESUMO,
                rotulo="Resumo",
                dimensoes={DimensaoCoerencia.ADERENCIA_VAGA: _resultado(80)},
                sem_correspondencia_no_perfil=True,
            )

    def test_recusa_rotulo_em_branco(self):
        with pytest.raises(ValueError, match="rótulo"):
            AvaliacaoSecao(
                tipo=TipoSecaoAvaliada.RESUMO,
                rotulo=" ",
                dimensoes={
                    DimensaoCoerencia.FIDELIDADE_PERFIL: _resultado(80),
                    DimensaoCoerencia.ADERENCIA_VAGA: _resultado(80),
                },
            )

    def test_as_dimensoes_nao_mudam_depois_de_criada(self):
        dimensoes = {
            DimensaoCoerencia.FIDELIDADE_PERFIL: _resultado(80),
            DimensaoCoerencia.ADERENCIA_VAGA: _resultado(80),
        }
        secao = AvaliacaoSecao(tipo=TipoSecaoAvaliada.RESUMO, rotulo="Resumo", dimensoes=dimensoes)

        dimensoes[DimensaoCoerencia.ADERENCIA_VAGA] = _resultado(0)

        assert secao.dimensoes[DimensaoCoerencia.ADERENCIA_VAGA].score == 80
        with pytest.raises(TypeError):
            secao.dimensoes[DimensaoCoerencia.ADERENCIA_VAGA] = _resultado(0)


class TestAvaliacaoCoerencia:
    def test_o_score_geral_e_a_media_dos_scores_das_secoes(self):
        avaliacao = AvaliacaoCoerencia(
            secoes=(
                _secao_de_resumo(_resultado(80), _resultado(80)),
                _secao_de_resumo(_resultado(60), _resultado(60)),
                _secao_de_resumo(_resultado(10), _resultado(10)),
            )
        )

        assert avaliacao.score_geral == 50

    def test_lista_so_as_secoes_sinalizadas_na_ordem_original(self):
        boa = _secao_de_resumo(_resultado(90), _resultado(90))
        fraca = _secao_de_resumo(_resultado(10), _resultado(10))
        incerta = _secao_de_resumo(_resultado(90, confianca=0.1), _resultado(90))
        avaliacao = AvaliacaoCoerencia(secoes=(fraca, boa, incerta))

        assert avaliacao.secoes_sinalizadas == (fraca, incerta)

    def test_sem_secoes_nao_ha_avaliacao(self):
        with pytest.raises(ValueError, match="seção"):
            AvaliacaoCoerencia(secoes=())

    def test_a_lista_de_secoes_vira_tupla(self):
        secao = _secao_de_resumo(_resultado(90), _resultado(90))

        avaliacao = AvaliacaoCoerencia(secoes=[secao])

        assert avaliacao.secoes == (secao,)


class TestAcaoSugerida:
    @pytest.mark.parametrize("dimensao", list(DimensaoCoerencia))
    def test_toda_dimensao_tem_uma_acao_em_texto(self, dimensao):
        acao = acao_sugerida(dimensao)

        assert isinstance(acao, str)
        assert acao.strip()

    def test_as_acoes_das_dimensoes_sao_diferentes_entre_si(self):
        acoes = {acao_sugerida(dimensao) for dimensao in DimensaoCoerencia}

        assert len(acoes) == len(DimensaoCoerencia)

    def test_a_acao_de_fidelidade_manda_conferir_o_perfil(self):
        assert "perfil" in acao_sugerida(DimensaoCoerencia.FIDELIDADE_PERFIL).lower()


class TestCasarExperiencia:
    def _perfil(self) -> tuple[ExperienciaParaAvaliacao, ...]:
        return (
            ExperienciaParaAvaliacao(
                descricao="Plataforma de pagamentos", cargo="Dev Python", empresa="Acme S.A.", periodo="Jan 2020 - Dez 2022"
            ),
            ExperienciaParaAvaliacao(
                descricao="Dados", cargo="Analista", empresa="Beta", periodo="2023 - Atual"
            ),
        )

    def test_casa_por_empresa_e_periodo(self):
        casada = casar_experiencia("Beta", "2023 - Atual", "Analista", self._perfil())

        assert casada == self._perfil()[1]

    def test_ignora_caixa_acento_e_pontuacao(self):
        casada = casar_experiencia("ACME s.a", "jan 2020 – dez 2022", "Dev Python", self._perfil())

        assert casada is not None
        assert casada.empresa == "Acme S.A."

    def test_ignora_acentos_da_empresa(self):
        perfil = (
            ExperienciaParaAvaliacao(
                descricao="x", cargo="Dev", empresa="Cafeteria São João", periodo="2021"
            ),
        )

        casada = casar_experiencia("cafeteria sao joao", "2021", "Dev", perfil)

        assert casada == perfil[0]

    def test_sem_correspondencia_devolve_none(self):
        assert casar_experiencia("Gama", "2019", "Dev", self._perfil()) is None

    def test_empresa_igual_com_periodo_diferente_nao_casa(self):
        assert casar_experiencia("Beta", "2010 - 2012", "Analista", self._perfil()) is None

    def test_empresa_repetida_escolhe_o_periodo_certo(self):
        perfil = (
            ExperienciaParaAvaliacao(descricao="antiga", cargo="Júnior", empresa="Acme", periodo="2015 - 2017"),
            ExperienciaParaAvaliacao(descricao="recente", cargo="Sênior", empresa="Acme", periodo="2018 - 2021"),
        )

        casada = casar_experiencia("Acme", "2018 - 2021", "Sênior", perfil)

        assert casada is not None
        assert casada.descricao == "recente"

    def test_mesma_empresa_e_periodo_desempata_pelo_cargo(self):
        perfil = (
            ExperienciaParaAvaliacao(descricao="dev", cargo="Dev", empresa="Acme", periodo="2020"),
            ExperienciaParaAvaliacao(descricao="lider", cargo="Líder Técnico", empresa="Acme", periodo="2020"),
        )

        casada = casar_experiencia("Acme", "2020", "lider tecnico", perfil)

        assert casada is not None
        assert casada.descricao == "lider"

    def test_mesma_empresa_e_periodo_sem_cargo_igual_fica_com_a_primeira(self):
        perfil = (
            ExperienciaParaAvaliacao(descricao="dev", cargo="Dev", empresa="Acme", periodo="2020"),
            ExperienciaParaAvaliacao(descricao="lider", cargo="Líder", empresa="Acme", periodo="2020"),
        )

        casada = casar_experiencia("Acme", "2020", "Arquiteto", perfil)

        assert casada is not None
        assert casada.descricao == "dev"

    def test_perfil_sem_experiencias_devolve_none(self):
        assert casar_experiencia("Acme", "2020", "Dev", ()) is None

    def test_empresa_em_branco_nunca_casa(self):
        perfil = (ExperienciaParaAvaliacao(descricao="x", cargo="Dev", empresa="", periodo=""),)

        assert casar_experiencia("", "", "Dev", perfil) is None
