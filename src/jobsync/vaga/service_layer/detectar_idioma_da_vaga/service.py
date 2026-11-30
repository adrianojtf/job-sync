"""Caso de uso: sugerir o idioma do currículo a partir da descrição da vaga."""
from __future__ import annotations

import logging

from jobsync.vaga.domain.detector_de_idioma_port import DetectorDeIdiomaPort
from jobsync.vaga.domain.idioma_detectado import IdiomaDetectado
from jobsync.vaga.service_layer.detectar_idioma_da_vaga.dtos import DetectarIdiomaDaVagaInputDto
from jobsync.vaga.service_layer.detectar_idioma_da_vaga.validator import (
    DetectarIdiomaDaVagaInputValidator,
)

logger = logging.getLogger(__name__)


class DetectarIdiomaDaVaga:
    """A detecção é uma conveniência: sem detector ou em caso de falha, vale o idioma padrão."""

    def __init__(self, detector: DetectorDeIdiomaPort | None) -> None:
        self._detector = detector

    def executar(self, input_dto: DetectarIdiomaDaVagaInputDto) -> IdiomaDetectado:
        DetectarIdiomaDaVagaInputValidator.validar(input_dto)
        if self._detector is None:
            logger.warning("Detector de idioma indisponível; usando o idioma padrão.")
            return IdiomaDetectado.padrao()
        try:
            resultado = self._detector.detectar(input_dto.descricao_vaga)
        except (RuntimeError, ValueError):
            logger.warning("Falha ao detectar o idioma da vaga; usando o idioma padrão.")
            return IdiomaDetectado.padrao()
        logger.info("Idioma da vaga: %s (confiança %.2f, detectado=%s).", resultado.idioma, resultado.confianca, resultado.detectado)
        return resultado
