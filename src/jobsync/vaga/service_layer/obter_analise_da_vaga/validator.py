"""Valida a entrada do caso de uso ObterAnaliseDaVaga."""
from jobsync.vaga.service_layer.obter_analise_da_vaga.dtos import ObterAnaliseDaVagaInputDto


class ObterAnaliseDaVagaInputValidator:
    @staticmethod
    def validar(input_dto: ObterAnaliseDaVagaInputDto) -> None:
        if not input_dto.vaga_id or not input_dto.vaga_id.strip():
            raise ValueError("O identificador da vaga é obrigatório.")
        if not input_dto.perfil_identificador or not input_dto.perfil_identificador.strip():
            raise ValueError("O identificador do perfil é obrigatório.")
