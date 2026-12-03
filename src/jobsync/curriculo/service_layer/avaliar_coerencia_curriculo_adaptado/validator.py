"""Valida a entrada do caso de uso AvaliarCoerenciaCurriculoAdaptado."""
from jobsync.curriculo.domain.contexto_vaga import IDIOMAS_ALVO_SUPORTADOS
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado.dtos import (
    AvaliarCoerenciaInputDto,
)


class AvaliarCoerenciaInputValidator:
    @staticmethod
    def validar(input_dto: AvaliarCoerenciaInputDto) -> None:
        if not input_dto.perfil_identificador or not input_dto.perfil_identificador.strip():
            raise ValueError("O identificador do perfil é obrigatório.")
        if not input_dto.descricao_vaga or not input_dto.descricao_vaga.strip():
            raise ValueError("A descrição da vaga é obrigatória.")
        if input_dto.idioma_alvo not in IDIOMAS_ALVO_SUPORTADOS:
            raise ValueError(
                f"idioma alvo inválido: '{input_dto.idioma_alvo}'. "
                f"Idiomas suportados: {sorted(IDIOMAS_ALVO_SUPORTADOS)}"
            )
        if input_dto.rascunho.experiencias is None:
            raise ValueError(
                "A avaliação exige um rascunho com experiências estruturadas, "
                "vindo do perfil estruturado."
            )
