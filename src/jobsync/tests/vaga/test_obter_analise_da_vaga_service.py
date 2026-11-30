from datetime import datetime, timezone

import pytest

from jobsync.vaga import AnaliseVaga, Vaga
from jobsync.vaga.adapters import VagaRepositoryFake
from jobsync.vaga.domain.exceptions import AnaliseDaVagaNaoEncontrada, VagaNaoEncontrada
from jobsync.vaga.service_layer.obter_analise_da_vaga import (
    ObterAnaliseDaVaga,
    ObterAnaliseDaVagaInputDto,
)

MOMENTO = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def _repositorio(com_analise):
    repositorio = VagaRepositoryFake()
    repositorio.salvar(Vaga(id="v1", perfil_identificador="p1", texto_descricao="Texto.", data_captura=MOMENTO))
    if com_analise:
        repositorio.salvar_analise("v1", AnaliseVaga((), (), "Texto."), MOMENTO)
    return repositorio


class TestObterAnaliseDaVaga:
    def test_devolve_a_vaga_com_a_analise_guardada(self):
        servico = ObterAnaliseDaVaga(_repositorio(com_analise=True))

        vaga = servico.executar(ObterAnaliseDaVagaInputDto("v1", "p1"))

        assert vaga.analise_vaga.texto_original == "Texto."
        assert vaga.analisada_em == MOMENTO

    def test_vaga_ainda_nao_analisada_nao_tem_analise(self):
        servico = ObterAnaliseDaVaga(_repositorio(com_analise=False))

        with pytest.raises(AnaliseDaVagaNaoEncontrada):
            servico.executar(ObterAnaliseDaVagaInputDto("v1", "p1"))

    def test_vaga_de_outro_perfil_nao_e_encontrada(self):
        servico = ObterAnaliseDaVaga(_repositorio(com_analise=True))

        with pytest.raises(VagaNaoEncontrada):
            servico.executar(ObterAnaliseDaVagaInputDto("v1", "outro"))

    def test_rejeita_identificador_vazio(self):
        servico = ObterAnaliseDaVaga(_repositorio(com_analise=True))

        with pytest.raises(ValueError, match="obrigatório"):
            servico.executar(ObterAnaliseDaVagaInputDto("", "p1"))
