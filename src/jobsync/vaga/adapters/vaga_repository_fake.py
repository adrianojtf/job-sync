"""Implementação em memória (fake) de VagaRepository para testes."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime

from jobsync.vaga.domain.analise_de_vaga_repository import AnaliseDeVagaRepository
from jobsync.vaga.domain.analise_vaga import AnaliseVaga
from jobsync.vaga.domain.vaga import Vaga
from jobsync.vaga.domain.vaga_repository import VagaRepository


class VagaRepositoryFake(VagaRepository, AnaliseDeVagaRepository):
    """Fake em memória para testes de API e serviços."""

    def __init__(self) -> None:
        self._vagas: dict[str, Vaga] = {}
        self._convertidas: set[str] = set()

    def salvar(self, vaga: Vaga) -> Vaga:
        self._vagas[vaga.id] = vaga
        return vaga

    def listar_nao_convertidas(self, perfil_identificador: str) -> tuple[Vaga, ...]:
        itens = [
            v
            for v in self._vagas.values()
            if v.perfil_identificador == perfil_identificador
            and v.id not in self._convertidas
        ]
        itens.sort(key=lambda v: v.data_captura, reverse=True)
        return tuple(itens)

    def marcar_como_convertida(self, vaga_id: str) -> None:
        if vaga_id not in self._vagas:
            raise ValueError("Vaga não encontrada.")
        self._convertidas.add(vaga_id)

    def obter(self, vaga_id: str, perfil_identificador: str) -> Vaga | None:
        vaga = self._vagas.get(vaga_id)
        if vaga is None or vaga.perfil_identificador != perfil_identificador:
            return None
        return vaga

    def salvar_analise(self, vaga_id: str, analise: AnaliseVaga, analisada_em: datetime) -> None:
        if vaga_id not in self._vagas:
            raise ValueError("Vaga não encontrada.")
        self._vagas[vaga_id] = replace(self._vagas[vaga_id], analise_vaga=analise, analisada_em=analisada_em)

    def excluir(self, vaga_id: str, perfil_identificador: str) -> bool:
        if self.obter(vaga_id, perfil_identificador) is None:
            return False
        del self._vagas[vaga_id]
        self._convertidas.discard(vaga_id)
        return True
