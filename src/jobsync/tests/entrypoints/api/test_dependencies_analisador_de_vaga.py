from unittest.mock import patch

from jobsync.entrypoints.api import dependencies
from jobsync.ats_score.adapters import AvaliadorDeEvidenciaJevClient
from jobsync.vaga.adapters.classificador_de_importancia_jev_client import (
    ClassificadorDeImportanciaJevClient,
)


class TestObterAnalisadorDeVaga:
    def test_usa_o_jev_para_classificar_a_importancia_quando_ele_esta_configurado(self):
        with patch.object(dependencies, "ClienteJev"), patch.object(
            dependencies, "obter_cliente_openai"
        ), patch.object(dependencies, "JobDescriptionAnalyzerClient") as analisador:
            dependencies._obter_analisador_de_vaga()

        classificador = analisador.call_args.kwargs["classificador"]
        assert isinstance(classificador, ClassificadorDeImportanciaJevClient)

    def test_sem_o_jev_configurado_o_analisador_segue_sem_classificador(self):
        with patch.object(dependencies, "ClienteJev", side_effect=ValueError("sem chave")), patch.object(
            dependencies, "obter_cliente_openai"
        ), patch.object(dependencies, "JobDescriptionAnalyzerClient") as analisador:
            dependencies._obter_analisador_de_vaga()

        assert analisador.call_args.kwargs["classificador"] is None


class TestObterCalcularAtsScore:
    def test_usa_o_jev_para_avaliar_a_evidencia_quando_ele_esta_configurado(self):
        with patch.object(dependencies, "ClienteJev"), patch.object(
            dependencies, "CalcularAtsScore"
        ) as calculo:
            dependencies._obter_calcular_ats_score()

        avaliador = calculo.call_args.kwargs["avaliador_de_evidencia"]
        assert isinstance(avaliador, AvaliadorDeEvidenciaJevClient)

    def test_sem_o_jev_configurado_o_calculo_segue_sem_avaliador(self):
        with patch.object(dependencies, "ClienteJev", side_effect=ValueError("sem chave")), patch.object(
            dependencies, "CalcularAtsScore"
        ) as calculo:
            dependencies._obter_calcular_ats_score()

        assert calculo.call_args.kwargs["avaliador_de_evidencia"] is None
