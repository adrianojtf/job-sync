"""Valida a entrada do caso de uso AnalisarVagaCapturada."""
from jobsync.vaga.service_layer.analisar_vaga_capturada.dtos import AnalisarVagaCapturadaInputDto


class AnalisarVagaCapturadaInputValidator:
    @staticmethod
    def validar(input_dto: AnalisarVagaCapturadaInputDto) -> None:
        if not input_dto.vaga_id or not input_dto.vaga_id.strip():
            raise ValueError("O identificador da vaga é obrigatório.")
        if not input_dto.perfil_identificador or not input_dto.perfil_identificador.strip():
            raise ValueError("O identificador do perfil é obrigatório.")
