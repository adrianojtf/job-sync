from dataclasses import replace

import pytest

from jobsync.ats_score.domain.avaliacao_requisito import AvaliacaoRequisito, SituacaoRequisito as S
from jobsync.ats_score.domain.calculador_de_nota import CalculadorDeNota, FaixaDaNota
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico as Categoria,
    ImportanciaRequisito as Importancia,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)

OBR, ESP, DES, CTX = (
    Importancia.OBRIGATORIO,
    Importancia.ESPERADO,
    Importancia.DESEJAVEL,
    Importancia.CONTEXTO,
)


def _av(nome, situacao, importancia=OBR, categoria=Categoria.TECNOLOGIA, grupo=None, barreira=False, tipo=None):
    requisito = RequisitoTecnico(
        nome=nome,
        categoria=categoria,
        tipo=tipo or TipoRequisitoTecnico.EXPLICITO,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
        importancia=importancia,
        importancia_incerta=False,
        grupo=grupo,
        barreira=barreira,
    )
    return AvaliacaoRequisito(requisito, situacao)


def _calcular(*avaliacoes):
    return CalculadorDeNota().calcular(avaliacoes)


class TestCalculadorDeNota:
    def test_tudo_coberto_da_nota_maxima_na_faixa_alta(self):
        resultado = _calcular(_av("java", S.APENAS_CITADO, OBR), _av("kafka", S.APENAS_CITADO, ESP))

        assert resultado.nota == 100
        assert resultado.faixa == FaixaDaNota.ALTA
        assert resultado.inconclusiva is False

    def test_os_pesos_sao_70_20_10_renormalizados_pelas_classes_presentes(self):
        so_obrigatorios = _calcular(_av("a", S.APENAS_CITADO))
        com_esperado_ausente = _calcular(_av("a", S.APENAS_CITADO), _av("b", S.AUSENTE, ESP))
        com_desejavel_ausente = _calcular(_av("a", S.APENAS_CITADO), _av("b", S.AUSENTE, DES))

        assert so_obrigatorios.nota == 100
        assert com_esperado_ausente.nota == 78
        assert com_desejavel_ausente.nota == 88

    @pytest.mark.parametrize(
        ("situacao", "esperada"),
        [(S.APENAS_CITADO, 100), (S.ADJACENTE, 85), (S.PARCIAL, 75), (S.INCERTO, 75), (S.AUSENTE, 50)],
    )
    def test_cada_situacao_vale_uma_fracao_do_requisito(self, situacao, esperada):
        resultado = _calcular(_av("a", S.APENAS_CITADO), _av("b", situacao))

        assert resultado.nota == esperada

    def test_obrigatorio_ausente_limita_a_nota_a_69(self):
        resultado = _calcular(_av("a", S.APENAS_CITADO), _av("b", S.APENAS_CITADO), _av("c", S.APENAS_CITADO), _av("d", S.AUSENTE))

        assert resultado.nota == 69
        assert resultado.faixa == FaixaDaNota.BAIXA

    def test_obrigatorio_parcial_limita_a_nota_a_84(self):
        avaliacoes = [_av(nome, S.APENAS_CITADO) for nome in "abcdefg"] + [_av("h", S.PARCIAL)]

        resultado = _calcular(*avaliacoes)

        assert resultado.nota == 84
        assert resultado.faixa == FaixaDaNota.MEDIA

    def test_barreira_ausente_limita_a_nota_a_49(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("fintech", S.AUSENTE, categoria=Categoria.SETOR, barreira=True),
        )

        assert resultado.nota == 49
        assert resultado.faixa == FaixaDaNota.MUITO_BAIXA

    def test_barreira_incerta_limita_a_69_e_avisa(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("espanhol", S.INCERTO, categoria=Categoria.IDIOMA, barreira=True),
        )

        assert resultado.nota == 69
        assert any(a.tipo == "IDIOMA_NAO_COMPROVADO" and a.requisito == "espanhol" for a in resultado.alertas)

    def test_barreira_de_setor_incerta_limita_a_69(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("fintech", S.INCERTO, categoria=Categoria.SETOR, barreira=True),
        )

        assert resultado.nota == 69

    def test_um_grupo_de_alternativas_pesa_uma_vez_pela_melhor_situacao(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("terraform", S.AUSENTE, grupo="iac"),
            _av("cloudformation", S.AUSENTE, grupo="iac"),
        )

        assert resultado.nota == 50

    def test_grupo_com_um_membro_coberto_vale_cobertura_total(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("terraform", S.APENAS_CITADO, grupo="iac"),
            _av("cloudformation", S.APENAS_CITADO, grupo="iac"),
        )

        assert resultado.nota == 100

    def test_o_grupo_tem_a_importancia_do_membro_mais_importante(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO, OBR),
            _av("a", S.AUSENTE, DES, grupo="g"),
            _av("b", S.AUSENTE, OBR, grupo="g"),
        )

        assert resultado.nota == 50

    def test_requisito_de_contexto_nao_entra_na_nota(self):
        resultado = _calcular(_av("java", S.APENAS_CITADO), _av("empresa", S.AUSENTE, CTX))

        assert resultado.nota == 100

    def test_requisito_implicito_nao_entra_na_nota(self):
        resultado = _calcular(_av("java", S.APENAS_CITADO), _av("django", S.AUSENTE, tipo=TipoRequisitoTecnico.IMPLICITO))

        assert resultado.nota == 100

    def test_idioma_e_soft_skill_ficam_fora_da_nota_e_viram_alertas(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("ingles", S.INCERTO, categoria=Categoria.IDIOMA),
            _av("comunicacao", S.INCERTO, ESP, categoria=Categoria.SOFT_SKILL),
        )

        assert resultado.nota == 100
        assert {(a.tipo, a.requisito) for a in resultado.alertas} == {
            ("IDIOMA_NAO_COMPROVADO", "ingles"),
            ("SOFT_SKILL_SEM_EVIDENCIA", "comunicacao"),
        }

    def test_idioma_e_soft_skill_cobertos_nao_geram_alerta(self):
        resultado = _calcular(
            _av("java", S.APENAS_CITADO),
            _av("ingles", S.APENAS_CITADO, categoria=Categoria.IDIOMA),
            _av("comunicacao", S.APENAS_CITADO, ESP, categoria=Categoria.SOFT_SKILL),
        )

        assert resultado.alertas == ()

    def test_sem_nenhum_requisito_avaliavel_a_analise_e_inconclusiva(self):
        resultado = _calcular(_av("ingles", S.INCERTO, categoria=Categoria.IDIOMA))

        assert resultado.inconclusiva is True
        assert resultado.nota is None
        assert resultado.faixa is None
        assert len(resultado.alertas) == 1

    def test_sem_avaliacoes_a_analise_e_inconclusiva(self):
        resultado = _calcular()

        assert resultado.inconclusiva is True
        assert resultado.nota is None

    @pytest.mark.parametrize(
        ("pontos", "faixa"),
        [(100, FaixaDaNota.ALTA), (85, FaixaDaNota.ALTA), (84, FaixaDaNota.MEDIA), (70, FaixaDaNota.MEDIA), (69, FaixaDaNota.BAIXA), (50, FaixaDaNota.BAIXA), (49, FaixaDaNota.MUITO_BAIXA), (0, FaixaDaNota.MUITO_BAIXA)],
    )
    def test_faixas_da_nota(self, pontos, faixa):
        assert FaixaDaNota.da_nota(pontos) == faixa

    def test_acrescentar_evidencia_nunca_reduz_a_nota(self):
        situacoes = [S.AUSENTE, S.INCERTO, S.PARCIAL, S.ADJACENTE, S.APENAS_CITADO, S.COBERTO_COM_EVIDENCIA]
        base = [_av("a", S.APENAS_CITADO, OBR), _av("b", S.AUSENTE, ESP), _av("c", S.AUSENTE, OBR)]
        for indice in range(len(base)):
            anterior = None
            for situacao in situacoes:
                avaliacoes = list(base)
                avaliacoes[indice] = _av("x", situacao, base[indice].requisito.importancia)

                nota = CalculadorDeNota().calcular(avaliacoes).nota

                assert anterior is None or nota >= anterior
                anterior = nota


class TestAlertasDeIdiomaEVersao:
    def _alertas(self, situacao, motivo, categoria=Categoria.IDIOMA, nome="ingles"):
        avaliacao = _av(nome, situacao, categoria=categoria)
        return _calcular(replace(avaliacao, motivo=motivo)).alertas

    def test_idioma_abaixo_do_nivel_vira_alerta_proprio(self):
        alertas = self._alertas(S.INCERTO, "IDIOMA_ABAIXO_DO_NIVEL")

        assert [(a.tipo, a.requisito) for a in alertas] == [("IDIOMA_ABAIXO_DO_NIVEL", "ingles")]

    def test_idioma_sem_nivel_cefr_vira_alerta_proprio(self):
        alertas = self._alertas(S.INCERTO, "IDIOMA_SEM_NIVEL_CEFR")

        assert [(a.tipo, a.requisito) for a in alertas] == [("IDIOMA_SEM_NIVEL_CEFR", "ingles")]

    def test_versao_nao_citada_vira_alerta(self):
        alertas = self._alertas(S.PARCIAL, "VERSAO_NAO_CITADA", Categoria.TECNOLOGIA, "java 17")

        assert [(a.tipo, a.requisito) for a in alertas] == [("VERSAO_NAO_CITADA", "java 17")]
