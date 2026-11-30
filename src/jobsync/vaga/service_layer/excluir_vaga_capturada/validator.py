"""Valida a entrada do caso de uso ExcluirVagaCapturada."""
from jobsync.vaga.service_layer.excluir_vaga_capturada.dtos import ExcluirVagaCapturadaInputDto


class ExcluirVagaCapturadaInputValidator:
    @staticmethod
    def validar(input_dto: ExcluirVagaCapturadaInputDto) -> None:
        if not input_dto.vaga_id or not input_dto.vaga_id.strip():
            raise ValueError("O identificador da vaga é obrigatório.")
        if not input_dto.perfil_identificador or not input_dto.perfil_identificador.strip():
            raise ValueError("O identificador do perfil é obrigatório.")
