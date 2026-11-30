"""Valida a entrada do caso de uso DetectarIdiomaDaVaga."""
from jobsync.vaga.service_layer.detectar_idioma_da_vaga.dtos import DetectarIdiomaDaVagaInputDto


class DetectarIdiomaDaVagaInputValidator:
    @staticmethod
    def validar(input_dto: DetectarIdiomaDaVagaInputDto) -> None:
        if not input_dto.descricao_vaga or not input_dto.descricao_vaga.strip():
            raise ValueError("O texto da descrição da vaga é obrigatório.")
