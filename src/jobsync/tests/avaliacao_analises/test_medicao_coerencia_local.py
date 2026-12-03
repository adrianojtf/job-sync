import os

import pytest

from jobsync.curriculo.adapters.avaliador_coerencia_jev_client import AvaliadorCoerenciaJevClient
from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev
from jobsync.tests.avaliacao_analises.gabarito_coerencia import carregar_casos_de_coerencia
from jobsync.tests.avaliacao_analises.medicao_coerencia import (
    gerar_relatorio_de_coerencia,
    medir_coerencia,
    sugerir_limite,
)


@pytest.mark.skipif(
    not os.getenv("JOBSYNC_AVALIACAO") or not os.getenv("TYPESAFE_API_KEY"),
    reason="Defina JOBSYNC_AVALIACAO=1 e TYPESAFE_API_KEY para calibrar a coerência com o Jev.",
)
class TestCalibracaoDeCoerenciaLocal:
    def test_mede_os_gabaritos_e_sugere_o_limite_de_atencao(self):
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=ClienteJev())

        resultados = medir_coerencia(avaliador, carregar_casos_de_coerencia())

        print(gerar_relatorio_de_coerencia(resultados, sugerir_limite(resultados)))
        assert resultados
