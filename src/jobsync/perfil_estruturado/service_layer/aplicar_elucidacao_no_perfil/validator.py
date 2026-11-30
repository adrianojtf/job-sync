"""Validator de input para o caso de uso AplicarElucidacaoNoPerfil."""

from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil.dtos import (
    AplicarElucidacaoNoPerfilInputDto,
)


class AplicarElucidacaoNoPerfilInputValidator:
    @staticmethod
    def validar(input_dto: AplicarElucidacaoNoPerfilInputDto) -> None:
        """Levanta ValueError sem itens ou com algum item de texto vazio."""
        if not input_dto.itens:
            raise ValueError("Informe ao menos um item para gravar no perfil.")
        if any(not item.texto or not item.texto.strip() for item in input_dto.itens):
            raise ValueError("O texto de cada item não pode ser vazio.")
