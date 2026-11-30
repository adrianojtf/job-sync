"""Repository (Port) da análise guardada junto da vaga e da exclusão manual da vaga."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from jobsync.vaga.domain.analise_vaga import AnaliseVaga
from jobsync.vaga.domain.vaga import Vaga


class AnaliseDeVagaRepository(ABC):
    """Interface separada de `VagaRepository`: quem só captura e lista vagas não depende dela."""

    @abstractmethod
    def obter(self, vaga_id: str, perfil_identificador: str) -> Vaga | None:
        """Devolve a vaga do perfil, com a análise guardada, ou `None` se não existir."""
        raise NotImplementedError

    @abstractmethod
    def salvar_analise(self, vaga_id: str, analise: AnaliseVaga, analisada_em: datetime) -> None:
        """Guarda (ou substitui) a análise da vaga."""
        raise NotImplementedError

    @abstractmethod
    def excluir(self, vaga_id: str, perfil_identificador: str) -> bool:
        """Exclui a vaga, a descrição e a análise. Devolve falso se a vaga não é do perfil."""
        raise NotImplementedError
