import os
from datetime import date

import pytest

from jobsync.ats_score.domain.calcular_ats_score_service import CalcularAtsScore
from jobsync.tests.avaliacao_analises.fonte_local import CAMINHO_DO_MAPA_LOCAL, FonteLocal
from jobsync.tests.avaliacao_analises.gabarito import carregar_gabaritos
from jobsync.tests.avaliacao_analises.medidor import Medidor
from jobsync.tests.avaliacao_analises.relatorio import gerar_relatorio
from jobsync.vaga.adapters.job_description_analyzer_client import JobDescriptionAnalyzerClient

pytestmark = pytest.mark.skipif(
    not os.getenv("JOBSYNC_AVALIACAO") or not CAMINHO_DO_MAPA_LOCAL.exists(),
    reason="Defina JOBSYNC_AVALIACAO=1 e crie mapa-local.json para medir as análises com as vagas reais.",
)


class TestMedicaoLocal:
    def test_mede_a_analise_atual_com_as_vagas_do_autor(self):
        fonte = FonteLocal.a_partir_do_ambiente()
        medidor = Medidor(JobDescriptionAnalyzerClient(), CalcularAtsScore(), fonte)

        resultados = medidor.medir_todos(carregar_gabaritos(), execucoes=int(os.getenv("JOBSYNC_EXECUCOES", "1")))

        relatorio = gerar_relatorio(resultados, date.today())
        print(relatorio)
        assert len(resultados) == len(carregar_gabaritos())
