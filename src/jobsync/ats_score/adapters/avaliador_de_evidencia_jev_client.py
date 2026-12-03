"""Adapter Jev que avalia, por significado, se trechos do currículo comprovam um requisito."""
from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

from jobsync.ats_score.domain.avaliador_de_evidencia_port import (
    AvaliadorDeEvidenciaPort,
    PedidoDeEvidencia,
    RespostaDeEvidencia,
)
from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev, PerguntaNoul, PerguntaScore
from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa

_REQUISICOES_EM_PARALELO = 8
_RUBRICA_DE_USO = (
    "Nenhuma evidência: os trechos não mostram o requisito.",
    "Apenas citado: o requisito aparece em uma lista, sem mostrar uso.",
    "Usado: os trechos mostram o requisito aplicado em trabalho real.",
    "Usado com resultados: o uso vem com resultado ou volume mensurável.",
    "Aprofundado: os trechos mostram domínio, decisões técnicas ou liderança no requisito.",
)


class AvaliadorDeEvidenciaJevClient(AvaliadorDeEvidenciaPort):
    """Uma requisição por requisito: os trechos são o estado; a certeza e o nível de uso são as perguntas."""

    def __init__(self, cliente_jev: ClienteJev | None = None) -> None:
        self._cliente_jev = cliente_jev or ClienteJev()

    def avaliar(self, pedidos: Sequence[PedidoDeEvidencia]) -> tuple[RespostaDeEvidencia, ...]:
        if not pedidos:
            return ()
        with medir_etapa("avaliar_evidencias", pedidos=len(pedidos), threads=_REQUISICOES_EM_PARALELO):
            with ThreadPoolExecutor(max_workers=_REQUISICOES_EM_PARALELO) as executor:
                return tuple(executor.map(self._avaliar_um, pedidos))

    def _avaliar_um(self, pedido: PedidoDeEvidencia) -> RespostaDeEvidencia:
        nome = pedido.requisito.nome
        respostas = self._cliente_jev.avaliar(
            estado="\n".join(f"- {trecho}" for trecho in pedido.trechos),
            scores={
                "profundidade": PerguntaScore(
                    instrucoes=f"Qual é o nível de uso comprovado de '{nome}' nos trechos do currículo?",
                    criterios=_RUBRICA_DE_USO,
                )
            },
            nouls={
                "comprova": PerguntaNoul(
                    instrucoes=f"Os trechos do currículo comprovam experiência prática com '{nome}'?",
                    criterio_verdadeiro="Os trechos mostram o requisito aplicado em trabalho real, ainda que com outras palavras.",
                    criterio_falso="Os trechos não mostram o requisito, ou só o citam sem uso.",
                )
            },
        )
        return RespostaDeEvidencia(
            indice=pedido.indice,
            comprova=respostas.nouls["comprova"],
            nivel_de_uso=int(round(respostas.scores["profundidade"].pontuacao)),
        )
