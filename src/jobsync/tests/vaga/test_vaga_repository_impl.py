"""Testes de integração do VagaRepositoryImpl."""

from datetime import datetime, timezone

import pytest

from jobsync.perfil.adapters.perfil_repository_impl import PerfilRepositoryImpl
from jobsync.vaga import AnaliseVaga, Vaga
from jobsync.vaga.adapters import VagaRepositoryImpl
from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)


@pytest.fixture
def repositorio(pool_postgres):
    PerfilRepositoryImpl(pool_postgres).criar("matheus")
    PerfilRepositoryImpl(pool_postgres).criar("outra-pessoa")
    return VagaRepositoryImpl(pool_postgres)


def _criar_vaga(**overrides) -> Vaga:
    dados = dict(
        id="vaga-1",
        perfil_identificador="matheus",
        texto_descricao="Vaga para Engenheiro de Software",
        data_captura=datetime(2026, 7, 26, 10, 0, 0, tzinfo=timezone.utc),
        url_origem="https://exemplo.com/vaga/1",
    )
    dados.update(overrides)
    return Vaga(**dados)


class TestVagaRepositoryImpl:
    def test_salvar_e_listar_nao_convertidas(self, repositorio):
        vaga = _criar_vaga()

        repositorio.salvar(vaga)

        assert repositorio.listar_nao_convertidas("matheus") == (vaga,)

    def test_marcar_como_convertida_remove_da_listagem(self, repositorio):
        vaga = _criar_vaga()
        repositorio.salvar(vaga)

        repositorio.marcar_como_convertida(vaga.id)

        assert repositorio.listar_nao_convertidas("matheus") == ()

    def test_isolamento_entre_perfis_diferentes(self, repositorio):
        vaga_matheus = _criar_vaga(id="vaga-matheus", perfil_identificador="matheus")
        vaga_outra = _criar_vaga(id="vaga-outra", perfil_identificador="outra-pessoa")

        repositorio.salvar(vaga_matheus)
        repositorio.salvar(vaga_outra)

        assert repositorio.listar_nao_convertidas("matheus") == (vaga_matheus,)
        assert repositorio.listar_nao_convertidas("outra-pessoa") == (vaga_outra,)

    def test_ordena_por_data_captura_decrescente(self, repositorio):
        mais_antiga = _criar_vaga(id="vaga-antiga", data_captura=datetime(2026, 1, 1, tzinfo=timezone.utc))
        mais_recente = _criar_vaga(id="vaga-recente", data_captura=datetime(2026, 6, 1, tzinfo=timezone.utc))

        repositorio.salvar(mais_antiga)
        repositorio.salvar(mais_recente)

        assert repositorio.listar_nao_convertidas("matheus") == (mais_recente, mais_antiga)

    def test_salva_e_lista_cargo_empresa_e_local(self, repositorio):
        vaga = _criar_vaga(cargo="Engenheiro de Software", empresa="Barte", local="Brasil")

        repositorio.salvar(vaga)

        recuperada = repositorio.listar_nao_convertidas("matheus")[0]
        assert recuperada == vaga
        assert recuperada.cargo == "Engenheiro de Software"
        assert recuperada.empresa == "Barte"
        assert recuperada.local == "Brasil"

    def test_vaga_sem_dados_extraidos_volta_com_none(self, repositorio):
        repositorio.salvar(_criar_vaga())

        recuperada = repositorio.listar_nao_convertidas("matheus")[0]

        assert recuperada.cargo is None
        assert recuperada.empresa is None
        assert recuperada.local is None

    def test_vaga_gravada_antes_da_migracao_continua_sendo_listada(self, repositorio, pool_postgres):
        with pool_postgres.connection() as conexao:
            conexao.execute(
                """
                INSERT INTO vaga (id, perfil_identificador, texto_descricao, url_origem, data_captura, convertida_em_candidatura)
                VALUES ('vaga-antiga', 'matheus', 'Vaga antiga', NULL, '2026-01-01T00:00:00Z', FALSE)
                """
            )

        recuperada = repositorio.listar_nao_convertidas("matheus")[0]

        assert recuperada.id == "vaga-antiga"
        assert recuperada.cargo is None
        assert recuperada.empresa is None
        assert recuperada.local is None


def _analise() -> AnaliseVaga:
    requisito = RequisitoTecnico(
        "java",
        CategoriaRequisitoTecnico.TECNOLOGIA,
        TipoRequisitoTecnico.EXPLICITO,
        OrigemRequisitoTecnico.DESCRICAO_VAGA,
        importancia=ImportanciaRequisito.OBRIGATORIO,
        importancia_incerta=False,
    )
    return AnaliseVaga(requisitos=(requisito,), ambiguidade=(), texto_original="Vaga para Engenheiro de Software")


class TestVagaRepositoryImplAnalise:
    def test_obter_devolve_a_vaga_sem_analise_quando_ainda_nao_foi_analisada(self, repositorio):
        vaga = _criar_vaga()
        repositorio.salvar(vaga)

        obtida = repositorio.obter(vaga.id, "matheus")

        assert obtida == vaga
        assert obtida.analise_vaga is None

    def test_salva_e_le_a_analise_junto_da_vaga(self, repositorio):
        vaga = _criar_vaga()
        repositorio.salvar(vaga)
        momento = datetime(2026, 11, 30, 12, 0, 0, tzinfo=timezone.utc)

        repositorio.salvar_analise(vaga.id, _analise(), momento)
        obtida = repositorio.obter(vaga.id, "matheus")

        assert obtida.analise_vaga == _analise()
        assert obtida.analisada_em == momento

    def test_salvar_a_analise_de_novo_substitui_a_anterior(self, repositorio):
        vaga = _criar_vaga()
        repositorio.salvar(vaga)
        momento = datetime(2026, 11, 30, 12, 0, 0, tzinfo=timezone.utc)
        repositorio.salvar_analise(vaga.id, _analise(), momento)
        nova = AnaliseVaga(requisitos=(), ambiguidade=("x",), texto_original="Outro texto")

        repositorio.salvar_analise(vaga.id, nova, momento)

        assert repositorio.obter(vaga.id, "matheus").analise_vaga == nova

    def test_obter_nao_devolve_vaga_de_outro_perfil(self, repositorio):
        repositorio.salvar(_criar_vaga())

        assert repositorio.obter("vaga-1", "outra-pessoa") is None

    def test_obter_devolve_nada_para_vaga_inexistente(self, repositorio):
        assert repositorio.obter("nao-existe", "matheus") is None

    def test_excluir_remove_a_vaga_e_a_analise(self, repositorio):
        vaga = _criar_vaga()
        repositorio.salvar(vaga)
        repositorio.salvar_analise(vaga.id, _analise(), datetime(2026, 11, 30, tzinfo=timezone.utc))

        excluida = repositorio.excluir(vaga.id, "matheus")

        assert excluida is True
        assert repositorio.obter(vaga.id, "matheus") is None

    def test_excluir_vaga_de_outro_perfil_nao_remove(self, repositorio):
        repositorio.salvar(_criar_vaga())

        excluida = repositorio.excluir("vaga-1", "outra-pessoa")

        assert excluida is False
        assert repositorio.obter("vaga-1", "matheus") is not None

    def test_excluir_vaga_com_candidatura_mantem_a_candidatura(self, repositorio, pool_postgres):
        repositorio.salvar(_criar_vaga())
        with pool_postgres.connection() as conexao:
            conexao.execute(
                """
                INSERT INTO candidatura (id, perfil_identificador, vaga_id, empresa, cargo, status,
                                         data_aplicacao, data_ultima_mudanca_status)
                VALUES ('cand-1', 'matheus', 'vaga-1', 'Acme', 'Dev', 'APLICADO', now(), now())
                """
            )

        repositorio.excluir("vaga-1", "matheus")

        with pool_postgres.connection() as conexao:
            linha = conexao.execute("SELECT vaga_id FROM candidatura WHERE id = 'cand-1'").fetchone()
        assert linha == (None,)
