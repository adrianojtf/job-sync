"""Serviço de domínio: o orçamento de tamanho do currículo (JOB-0053, RF23 e RF24).

Limita os itens (conquistas e responsabilidades) de cada experiência pela antiguidade: o cargo mais
recente tem mais detalhe e os antigos são resumidos. A experiência marcada para compressão, como um
projeto pessoal sem relação com a vaga, recebe o limite mínimo. As conquistas têm prioridade sobre as
responsabilidades, a ordem de cada lista e a ordem cronológica dos cargos não mudam e o contexto e as
skills ficam intactos. Os limites miram um currículo de duas páginas e são estimativas a calibrar.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada

LIMITE_DO_MAIS_RECENTE = 8
LIMITE_DAS_RECENTES = 6
"""Segundo e terceiro cargos."""
LIMITE_DAS_MAIS_ANTIGAS = 4
LIMITE_COMPRIMIDA = 2
QUANTIDADE_DE_RECENTES = 3


class OrcamentoDeCurriculo:
    def aplicar(
        self, experiencias: Sequence[ExperienciaAdaptada], comprimir: Sequence[bool]
    ) -> tuple[ExperienciaAdaptada, ...]:
        """Corta os itens de cada experiência ao limite da posição dela, na ordem em que vieram."""
        return tuple(
            self._cortar(experiencia, LIMITE_COMPRIMIDA if comprimida else self._limite_da_posicao(posicao))
            for posicao, (experiencia, comprimida) in enumerate(zip(experiencias, comprimir, strict=True))
        )

    @staticmethod
    def _limite_da_posicao(posicao: int) -> int:
        if posicao == 0:
            return LIMITE_DO_MAIS_RECENTE
        return LIMITE_DAS_RECENTES if posicao < QUANTIDADE_DE_RECENTES else LIMITE_DAS_MAIS_ANTIGAS

    @staticmethod
    def _cortar(experiencia: ExperienciaAdaptada, limite: int) -> ExperienciaAdaptada:
        conquistas = experiencia.conquistas[:limite]
        responsabilidades = experiencia.responsabilidades[: max(limite - len(conquistas), 0)]
        return replace(experiencia, conquistas=conquistas, responsabilidades=responsabilidades)
