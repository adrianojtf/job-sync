"""Valida a entrada do caso de uso AuditarCurriculoAdaptado."""
from jobsync.curriculo.service_layer.auditar_curriculo_adaptado.dtos import AuditarCurriculoInputDto


class AuditarCurriculoInputValidator:
    @staticmethod
    def validar(input_dto: AuditarCurriculoInputDto) -> None:
        if not input_dto.perfil_identificador or not input_dto.perfil_identificador.strip():
            raise ValueError("O identificador do perfil é obrigatório.")
        if input_dto.rascunho.experiencias is None:
            raise ValueError(
                "A auditoria exige um rascunho com experiências estruturadas, vindo do perfil estruturado."
            )
