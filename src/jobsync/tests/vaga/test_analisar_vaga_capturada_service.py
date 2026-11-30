from datetime import datetime, timezone

import pytest

from jobsync.vaga import AnaliseVaga, Vaga
from jobsync.vaga.adapters import VagaRepositoryFake
from jobsync.vaga.domain.exceptions import VagaNaoEncontrada
from jobsync.vaga.service_layer.analisar_vaga_capturada import (
    AnalisarVagaCapturada,
    AnalisarVagaCapturadaInputDto,
    AnaliseDaVagaIndisponivel,
)

MOMENTO = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


class AnalisadorFake:
    def __init__(self, erro=None):
        self.erro = erro
        self.descricao = None

    def analisar(self, descricao_vaga):
        self.descricao = descricao_vaga
        if self.erro is not None:
            raise self.erro
        return AnaliseVaga(requisitos=(), ambiguidade=(), texto_original=descricao_vaga)


def _repositorio_com_vaga():
    repositorio = VagaRepositoryFake()
    repositorio.salvar(
        Vaga(id="v1", perfil_identificador="p1", texto_descricao="Vaga de Java.", data_captura=MOMENTO)
    )
    return repositorio


class TestAnalisarVagaCapturada:
    def test_analisa_a_descricao_e_guarda_a_analise_na_vaga(self):
        repositorio = _repositorio_com_vaga()
        analisador = AnalisadorFake()
        servico = AnalisarVagaCapturada(repositorio, analisador, agora=lambda: MOMENTO)

        vaga = servico.executar(AnalisarVagaCapturadaInputDto("v1", "p1"))

        assert analisador.descricao == "Vaga de Java."
        assert vaga.analise_vaga.texto_original == "Vaga de Java."
        assert vaga.analisada_em == MOMENTO
        assert repositorio.obter("v1", "p1").analise_vaga == vaga.analise_vaga

    def test_vaga_inexistente_ou_de_outro_perfil_nao_e_encontrada(self):
        servico = AnalisarVagaCapturada(_repositorio_com_vaga(), AnalisadorFake(), agora=lambda: MOMENTO)

        with pytest.raises(VagaNaoEncontrada):
            servico.executar(AnalisarVagaCapturadaInputDto("v1", "outro-perfil"))

    @pytest.mark.parametrize("erro", [RuntimeError("openai fora"), ValueError("resposta inválida")])
    def test_falha_do_analisador_vira_indisponibilidade_e_nao_guarda_nada(self, erro):
        repositorio = _repositorio_com_vaga()
        servico = AnalisarVagaCapturada(repositorio, AnalisadorFake(erro=erro), agora=lambda: MOMENTO)

        with pytest.raises(AnaliseDaVagaIndisponivel):
            servico.executar(AnalisarVagaCapturadaInputDto("v1", "p1"))

        assert repositorio.obter("v1", "p1").analise_vaga is None

    @pytest.mark.parametrize(("vaga_id", "perfil"), [("", "p1"), ("v1", " ")])
    def test_rejeita_identificadores_vazios(self, vaga_id, perfil):
        servico = AnalisarVagaCapturada(_repositorio_com_vaga(), AnalisadorFake())

        with pytest.raises(ValueError, match="obrigatório"):
            servico.executar(AnalisarVagaCapturadaInputDto(vaga_id, perfil))

    def test_analisar_de_novo_substitui_a_analise(self):
        repositorio = _repositorio_com_vaga()
        servico = AnalisarVagaCapturada(repositorio, AnalisadorFake(), agora=lambda: MOMENTO)
        servico.executar(AnalisarVagaCapturadaInputDto("v1", "p1"))
        depois = datetime(2026, 12, 1, tzinfo=timezone.utc)
        servico_novo = AnalisarVagaCapturada(repositorio, AnalisadorFake(), agora=lambda: depois)

        servico_novo.executar(AnalisarVagaCapturadaInputDto("v1", "p1"))

        assert repositorio.obter("v1", "p1").analisada_em == depois
