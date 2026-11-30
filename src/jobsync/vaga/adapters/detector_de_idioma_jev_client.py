"""Adapter Jev que detecta o idioma de uma descrição de vaga com uma pergunta Choice."""
from __future__ import annotations

from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev, PerguntaEscolha
from jobsync.vaga.domain.detector_de_idioma_port import DetectorDeIdiomaPort
from jobsync.vaga.domain.idioma_detectado import IdiomaDetectado

TAMANHO_DA_AMOSTRA = 1500
LIMIAR_DE_CONFIANCA = 0.6
_OUTRO = "outro"

_PERGUNTA = PerguntaEscolha(
    instrucoes="Em que idioma está escrita a maior parte do texto desta descrição de vaga?",
    criterios={
        "pt": "Português.",
        "en": "Inglês.",
        _OUTRO: "Qualquer outro idioma, ou texto sem idioma identificável.",
    },
)


class DetectorDeIdiomaJevClient(DetectorDeIdiomaPort):
    """Envia só o início do texto ao Jev; confiança baixa ou outro idioma resultam no padrão."""

    def __init__(
        self,
        cliente_jev: ClienteJev | None = None,
        limiar_de_confianca: float = LIMIAR_DE_CONFIANCA,
    ) -> None:
        self._cliente_jev = cliente_jev or ClienteJev()
        self._limiar_de_confianca = limiar_de_confianca

    def detectar(self, descricao_vaga: str) -> IdiomaDetectado:
        respostas = self._cliente_jev.avaliar_escolhas(
            estado=descricao_vaga[:TAMANHO_DA_AMOSTRA],
            perguntas={"idioma": _PERGUNTA},
        )
        resposta = respostas["idioma"]
        if resposta.escolha == _OUTRO or resposta.confianca < self._limiar_de_confianca:
            return IdiomaDetectado.padrao(resposta.confianca)
        return IdiomaDetectado(idioma=resposta.escolha, confianca=resposta.confianca, detectado=True)
