"""Validator de input para o caso de uso RedigirElucidacao."""

from jobsync.curriculo.service_layer.redigir_elucidacao.dtos import RedigirElucidacaoInputDto


class RedigirElucidacaoInputValidator:
    @staticmethod
    def validar(input_dto: RedigirElucidacaoInputDto) -> None:
        """Levanta ValueError se o candidato não respondeu nada."""
        if not any(resposta.resposta for resposta in input_dto.respostas):
            raise ValueError("Informe ao menos uma resposta do candidato.")
