"""Serviço de domínio: atribui cada conquista a um único cargo (JOB-0053, RF7).

O banco de conquistas do usuário pode repetir a mesma realização em cargos diferentes. O alocador
mantém a conquista só no cargo de maior afinidade com a vaga; no empate, fica no cargo de menor
posição de origem. A repetição dentro de um mesmo cargo não é tocada. É determinístico e sem IA.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.shared_kernel.domain.conquistas_parecidas import sao_parecidas
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto
from jobsync.vaga.domain.analise_vaga import AnaliseVaga

Afinidade = Callable[[str, int], float]
"""Afinidade da conquista, tratada como parte do cargo na posição dada, com a vaga: maior é melhor."""


def afinidade_com_a_vaga(analise: AnaliseVaga) -> Afinidade:
    """Quantos requisitos da vaga a conquista cita; a posição do cargo não pesa."""
    nomes = tuple(n for n in (normalizar_texto(r.nome) for r in analise.requisitos) if n)

    def afinidade(conquista: str, indice: int) -> float:
        texto = f" {normalizar_texto(conquista)} "
        return float(sum(1 for nome in nomes if f" {nome} " in texto))

    return afinidade


class AlocadorDeConquistas:
    def alocar(
        self, experiencias: Sequence[ExperienciaParaAvaliacao], afinidade: Afinidade
    ) -> Mapping[int, tuple[str, ...]]:
        """Devolve, por posição de cargo, as conquistas que ficam nele, na ordem de origem."""
        return {
            indice: tuple(
                conquista
                for conquista in experiencia.conquistas
                if self._dono(conquista, experiencias, afinidade) == indice
            )
            for indice, experiencia in enumerate(experiencias)
        }

    @staticmethod
    def _dono(conquista: str, experiencias: Sequence[ExperienciaParaAvaliacao], afinidade: Afinidade) -> int:
        """O cargo que fica com a conquista: o de maior afinidade entre os que a têm; no empate, o primeiro."""
        candidatos = [
            indice
            for indice, outra in enumerate(experiencias)
            if any(sao_parecidas(conquista, existente) for existente in outra.conquistas)
        ]
        return max(candidatos, key=lambda indice: (afinidade(conquista, indice), -indice))
