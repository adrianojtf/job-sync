import pytest

from jobsync.curriculo.domain.pendencia_do_curriculo import (
    CodigoDePendencia,
    PendenciaDoCurriculo,
    SeveridadeDaPendencia,
    ha_critica,
    resumo_para_log,
)


def _pendencia(severidade=SeveridadeDaPendencia.ATENCAO, **campos):
    return PendenciaDoCurriculo(
        codigo=campos.pop("codigo", CodigoDePendencia.METRICA_FRACA),
        severidade=severidade,
        secao=campos.pop("secao", "Experiências"),
        mensagem=campos.pop("mensagem", "Conquista sem número."),
        acao=campos.pop("acao", "Inclua o resultado."),
    )


class TestPendenciaDoCurriculo:
    def test_exige_mensagem_e_acao(self):
        with pytest.raises(ValueError):
            _pendencia(mensagem=" ")
        with pytest.raises(ValueError):
            _pendencia(acao="")

    def test_ha_critica_so_com_severidade_critica(self):
        assert not ha_critica((_pendencia(),))
        assert ha_critica((_pendencia(), _pendencia(SeveridadeDaPendencia.CRITICA)))
        assert not ha_critica(())

    def test_os_codigos_seguem_a_tabela_da_techspec(self):
        assert {c.value for c in CodigoDePendencia} == {
            "OBRIGATORIO_SEM_EVIDENCIA",
            "IDIOMA_ABAIXO_DO_NIVEL",
            "IDIOMA_SEM_NIVEL_CEFR",
            "VERSAO_NAO_CONFIRMADA",
            "METRICA_REPETIDA",
            "RESPONSABILIDADES_CLONADAS",
            "SKILL_SEM_EVIDENCIA",
            "VOZ_OU_TEMPO_MISTURADOS",
            "METRICA_FRACA",
            "PROJETO_PESSOAL_EM_DESTAQUE",
            "PERIODOS_SOBREPOSTOS",
        }


class TestResumoParaLog:
    def test_so_traz_contagens_por_codigo_e_severidade(self):
        pendencias = (
            _pendencia(SeveridadeDaPendencia.CRITICA, codigo=CodigoDePendencia.OBRIGATORIO_SEM_EVIDENCIA, mensagem="Kafka"),
            _pendencia(),
            _pendencia(),
        )

        resumo = resumo_para_log(pendencias)

        assert resumo == "METRICA_FRACA=2 OBRIGATORIO_SEM_EVIDENCIA=1 criticas=1 atencao=2"
        assert "Kafka" not in resumo

    def test_sem_pendencias_zera_as_contagens(self):
        assert resumo_para_log(()) == "criticas=0 atencao=0"
