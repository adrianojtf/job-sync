from datetime import datetime, timezone

from jobsync.vaga import AnaliseVaga, Vaga


class TestVaga:
    def test_a_analise_e_opcional(self):
        vaga = Vaga(
            id="v1",
            perfil_identificador="p1",
            texto_descricao="Texto.",
            data_captura=datetime(2026, 11, 30, tzinfo=timezone.utc),
        )

        assert vaga.analise_vaga is None
        assert vaga.analisada_em is None

    def test_guarda_a_analise_e_o_momento_em_que_foi_feita(self):
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Texto.")
        momento = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)

        vaga = Vaga(
            id="v1",
            perfil_identificador="p1",
            texto_descricao="Texto.",
            data_captura=momento,
            analise_vaga=analise,
            analisada_em=momento,
        )

        assert vaga.analise_vaga == analise
        assert vaga.analisada_em == momento
