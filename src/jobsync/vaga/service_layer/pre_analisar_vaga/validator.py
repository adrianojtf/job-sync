"""Validator de input para o caso de uso PreAnalisarVaga."""

from jobsync.vaga.service_layer.pre_analisar_vaga.dtos import PreAnalisarVagaInputDto


class PreAnalisarVagaInputValidator:
    """Valida os dados de entrada do caso de uso."""

    @staticmethod
    def validar(input_dto: PreAnalisarVagaInputDto) -> None:
        """Valida o DTO de entrada e levanta ValueError se inválido."""
        if not input_dto.descricao_vaga or not input_dto.descricao_vaga.strip():
            raise ValueError("A descrição da vaga é obrigatória.")
        if not input_dto.perfil_identificador or not input_dto.perfil_identificador.strip():
            raise ValueError("O perfil de quem pede a pré-análise é obrigatório.")
