"""Exceções do caso de uso AvaliarCoerenciaCurriculoAdaptado."""


class AvaliacaoCoerenciaIndisponivel(RuntimeError):
    """Indica que o provedor não conseguiu avaliar todas as seções; não há resultado parcial."""

    def __init__(self) -> None:
        super().__init__("O serviço de avaliação de coerência está indisponível.")


class PerfilDeOrigemNaoEncontrado(LookupError):
    """O perfil que serve de base para a avaliação não existe."""

    def __init__(self) -> None:
        super().__init__("Perfil de origem do rascunho não encontrado.")
