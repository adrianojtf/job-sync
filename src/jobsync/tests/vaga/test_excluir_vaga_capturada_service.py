from datetime import datetime, timezone

import pytest

from jobsync.vaga import Vaga
from jobsync.vaga.adapters import VagaRepositoryFake
from jobsync.vaga.domain.exceptions import VagaNaoEncontrada
from jobsync.vaga.service_layer.excluir_vaga_capturada import (
    ExcluirVagaCapturada,
    ExcluirVagaCapturadaInputDto,
)


def _repositorio():
    repositorio = VagaRepositoryFake()
    repositorio.salvar(
        Vaga(
            id="v1",
            perfil_identificador="p1",
            texto_descricao="Texto.",
            data_captura=datetime(2026, 11, 30, tzinfo=timezone.utc),
        )
    )
    return repositorio


class TestExcluirVagaCapturada:
    def test_exclui_a_vaga_do_perfil(self):
        repositorio = _repositorio()
        servico = ExcluirVagaCapturada(repositorio)

        servico.executar(ExcluirVagaCapturadaInputDto("v1", "p1"))

        assert repositorio.obter("v1", "p1") is None

    def test_vaga_de_outro_perfil_nao_e_excluida(self):
        repositorio = _repositorio()
        servico = ExcluirVagaCapturada(repositorio)

        with pytest.raises(VagaNaoEncontrada):
            servico.executar(ExcluirVagaCapturadaInputDto("v1", "outro"))

        assert repositorio.obter("v1", "p1") is not None

    def test_vaga_inexistente_nao_e_encontrada(self):
        servico = ExcluirVagaCapturada(_repositorio())

        with pytest.raises(VagaNaoEncontrada):
            servico.executar(ExcluirVagaCapturadaInputDto("nao-existe", "p1"))

    def test_rejeita_identificador_vazio(self):
        servico = ExcluirVagaCapturada(_repositorio())

        with pytest.raises(ValueError, match="obrigatório"):
            servico.executar(ExcluirVagaCapturadaInputDto("v1", ""))
