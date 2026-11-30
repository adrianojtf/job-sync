"""Testes do achado do ATS: destino, tipo de evidência e experiência alvo (JOB-0049)."""
import pytest

from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo, TipoDeEvidencia
from jobsync.curriculo.domain.sugestoes_ats import SugestoesAts


class TestAchadoAts:
    def test_aparar_requisito(self):
        achado = AchadoAts(
            requisito="  Docker ",
            lacuna_real=False,
            destino=DestinoDoConteudo.RESPONSABILIDADE,
            tipo_evidencia=TipoDeEvidencia.USO,
        )

        assert achado.requisito == "Docker"

    @pytest.mark.parametrize("requisito", ["", "   "])
    def test_requisito_vazio_levanta_erro(self, requisito):
        with pytest.raises(ValueError):
            AchadoAts(
                requisito=requisito,
                lacuna_real=True,
                destino=DestinoDoConteudo.SKILL,
                tipo_evidencia=TipoDeEvidencia.USO,
            )

    def test_indice_padrao_e_nulo(self):
        achado = AchadoAts("Kafka", True, DestinoDoConteudo.SKILL, TipoDeEvidencia.USO)

        assert achado.indice_experiencia is None

    def test_indice_negativo_levanta_erro(self):
        with pytest.raises(ValueError):
            AchadoAts("Kafka", True, DestinoDoConteudo.SKILL, TipoDeEvidencia.USO, indice_experiencia=-1)


class TestAchadoAtsDeResposta:
    def test_converte_valores_validos_ignorando_caixa(self):
        achado = AchadoAts.de_resposta(
            requisito="PostgreSQL",
            lacuna_real=False,
            destino="conquista",
            tipo_evidencia="resultado",
            indice_experiencia=1,
            quantidade_experiencias=3,
        )

        assert achado.destino is DestinoDoConteudo.CONQUISTA
        assert achado.tipo_evidencia is TipoDeEvidencia.RESULTADO
        assert achado.indice_experiencia == 1

    @pytest.mark.parametrize("destino", ["", "inventado", None, 7])
    def test_destino_desconhecido_vira_responsabilidade(self, destino):
        achado = AchadoAts.de_resposta("Java", False, destino, "uso", 0, 2)

        assert achado.destino is DestinoDoConteudo.RESPONSABILIDADE

    @pytest.mark.parametrize("tipo", ["", "inventado", None])
    def test_tipo_desconhecido_vira_uso(self, tipo):
        achado = AchadoAts.de_resposta("Java", False, "responsabilidade", tipo, 0, 2)

        assert achado.tipo_evidencia is TipoDeEvidencia.USO

    def test_tipo_desconhecido_em_conquista_vira_resultado(self):
        achado = AchadoAts.de_resposta("Java", False, "conquista", None, 0, 2)

        assert achado.tipo_evidencia is TipoDeEvidencia.RESULTADO

    @pytest.mark.parametrize("indice", [-1, 2, 99, "1", None, True, 1.5])
    def test_indice_fora_do_intervalo_ou_invalido_vira_nulo(self, indice):
        achado = AchadoAts.de_resposta("Java", False, "skill", "uso", indice, 2)

        assert achado.indice_experiencia is None

    def test_sem_experiencias_o_indice_vira_nulo(self):
        achado = AchadoAts.de_resposta("Java", False, "skill", "uso", 0, 0)

        assert achado.indice_experiencia is None


class TestSugestoesAtsAchados:
    def test_achados_padrao_e_vazio_e_nao_afeta_todas(self):
        sugestoes = SugestoesAts(ajustes_de_redacao=("a",), lacunas=("b",))

        assert sugestoes.achados == ()
        assert sugestoes.todas == ("a", "b")

    def test_guarda_os_achados_informados(self):
        achado = AchadoAts("Kafka", True, DestinoDoConteudo.SKILL, TipoDeEvidencia.USO)

        sugestoes = SugestoesAts(achados=(achado,))

        assert sugestoes.achados == (achado,)
