"""Exceções do caso de uso AnalisarVagaCapturada."""


class AnaliseDaVagaIndisponivel(RuntimeError):
    """Indica que o analisador de vagas não conseguiu produzir uma análise utilizável."""

    def __init__(self) -> None:
        super().__init__("O serviço de análise de vagas está indisponível.")
