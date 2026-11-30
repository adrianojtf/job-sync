"""Implementação PostgreSQL de VagaRepository."""
from __future__ import annotations

from datetime import datetime

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from jobsync.vaga.adapters.serializador_analise import analise_de_json, analise_para_json
from jobsync.vaga.domain.analise_de_vaga_repository import AnaliseDeVagaRepository
from jobsync.vaga.domain.analise_vaga import AnaliseVaga
from jobsync.vaga.domain.vaga import Vaga
from jobsync.vaga.domain.vaga_repository import VagaRepository


class VagaRepositoryImpl(VagaRepository, AnaliseDeVagaRepository):
    """Implementação PostgreSQL da porta de vagas capturadas."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def salvar(self, vaga: Vaga) -> Vaga:
        with self._pool.connection() as conexao:
            conexao.execute(
                """
                INSERT INTO vaga (id, perfil_identificador, texto_descricao, url_origem, data_captura, convertida_em_candidatura,
                                  cargo, empresa, local)
                VALUES (%s, %s, %s, %s, %s, FALSE, %s, %s, %s)
                """,
                (
                    vaga.id,
                    vaga.perfil_identificador,
                    vaga.texto_descricao,
                    vaga.url_origem,
                    vaga.data_captura,
                    vaga.cargo,
                    vaga.empresa,
                    vaga.local,
                ),
            )
        return vaga

    def listar_nao_convertidas(self, perfil_identificador: str) -> tuple[Vaga, ...]:
        with self._pool.connection() as conexao:
            linhas = conexao.execute(
                """
                SELECT id, perfil_identificador, texto_descricao, url_origem, data_captura, cargo, empresa, local
                FROM vaga
                WHERE perfil_identificador = %s AND NOT convertida_em_candidatura
                ORDER BY data_captura DESC, id COLLATE "C" ASC
                """,
                (perfil_identificador,),
            ).fetchall()
        return tuple(self._linha_para_vaga(linha) for linha in linhas)

    def marcar_como_convertida(self, vaga_id: str) -> None:
        with self._pool.connection() as conexao:
            conexao.execute(
                "UPDATE vaga SET convertida_em_candidatura = TRUE WHERE id = %s",
                (vaga_id,),
            )

    def obter(self, vaga_id: str, perfil_identificador: str) -> Vaga | None:
        with self._pool.connection() as conexao:
            linha = conexao.execute(
                """
                SELECT id, perfil_identificador, texto_descricao, url_origem, data_captura, cargo, empresa, local,
                       analise_json, analisada_em
                FROM vaga
                WHERE id = %s AND perfil_identificador = %s
                """,
                (vaga_id, perfil_identificador),
            ).fetchone()
        return self._linha_para_vaga(linha) if linha else None

    def salvar_analise(self, vaga_id: str, analise: AnaliseVaga, analisada_em: datetime) -> None:
        with self._pool.connection() as conexao:
            conexao.execute(
                "UPDATE vaga SET analise_json = %s, analisada_em = %s WHERE id = %s",
                (Jsonb(analise_para_json(analise)), analisada_em, vaga_id),
            )

    def excluir(self, vaga_id: str, perfil_identificador: str) -> bool:
        with self._pool.connection() as conexao:
            cursor = conexao.execute(
                "DELETE FROM vaga WHERE id = %s AND perfil_identificador = %s",
                (vaga_id, perfil_identificador),
            )
        return cursor.rowcount > 0

    @staticmethod
    def _linha_para_vaga(linha: tuple) -> Vaga:
        id_, perfil_identificador, texto_descricao, url_origem, data_captura, cargo, empresa, local, *analise = linha
        analise_json, analisada_em = analise if analise else (None, None)
        return Vaga(
            id=id_,
            perfil_identificador=perfil_identificador,
            texto_descricao=texto_descricao,
            url_origem=url_origem,
            data_captura=data_captura,
            cargo=cargo,
            empresa=empresa,
            local=local,
            analise_vaga=analise_de_json(analise_json) if analise_json else None,
            analisada_em=analisada_em,
        )
