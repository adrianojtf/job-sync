"""Serviço de domínio: o título sob o nome do candidato (JOB-0053, RF22).

O título vem do cargo-alvo da vaga, mas só quando o candidato exerceu o cargo: nunca declara um
cargo ou uma senioridade que o perfil não sustenta. Sem esse respaldo, cai no título do perfil e,
depois, no cargo mais recente. É determinístico e sem IA; o usuário edita e confirma na revisão.
"""
from __future__ import annotations

from collections.abc import Sequence

from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto

_SENIORIDADES = frozenset({"junior", "jr", "pleno", "pl", "senior", "sr", "estagiario", "trainee"})
_ARTIGOS_E_PREPOSICOES = frozenset({"de", "da", "do", "das", "dos", "e", "a", "o", "em", "of", "the", "and"})


def _palavras(cargo: str) -> list[str]:
    return [p for p in normalizar_texto(cargo).split() if p not in _ARTIGOS_E_PREPOSICOES]


def _nucleo(cargo: str) -> frozenset[str]:
    return frozenset(p for p in _palavras(cargo) if p not in _SENIORIDADES)


def _senioridades(cargo: str) -> frozenset[str]:
    return frozenset(p for p in _palavras(cargo) if p in _SENIORIDADES)


class TituloDoCurriculo:
    @staticmethod
    def derivar(cargo_alvo: str, cargos_exercidos: Sequence[str], titulo_do_perfil: str = "") -> str:
        """O título do currículo; vazio quando não há nenhum dado do candidato que o sustente."""
        alvo = (cargo_alvo or "").strip()
        nucleo_do_alvo = _nucleo(alvo)
        if nucleo_do_alvo:
            exercidos = [c for c in cargos_exercidos if nucleo_do_alvo <= _nucleo(c)]
            if exercidos:
                return TituloDoCurriculo._sem_senioridade_nao_exercida(alvo, exercidos)
        return (titulo_do_perfil or "").strip() or next((c.strip() for c in cargos_exercidos if c.strip()), "")

    @staticmethod
    def _sem_senioridade_nao_exercida(alvo: str, exercidos: Sequence[str]) -> str:
        """Tira do alvo a palavra de senioridade que nenhum cargo exercido equivalente traz."""
        exercidas = frozenset().union(*(_senioridades(c) for c in exercidos))
        nao_exercidas = _senioridades(alvo) - exercidas
        if not nao_exercidas:
            return alvo
        return " ".join(p for p in alvo.split() if normalizar_texto(p) not in nao_exercidas)
