"""Adapter Jev que classifica a importância de requisitos com uma pergunta Choice por requisito."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from jobsync.shared_kernel.adapters.cliente_jev_client import ClienteJev, PerguntaEscolha
from jobsync.vaga.domain.analise_vaga import ImportanciaRequisito
from jobsync.vaga.domain.classificador_de_importancia_port import (
    ClassificacaoDeImportancia,
    ClassificadorDeImportanciaPort,
    PedidoDeImportancia,
)

_OPCOES = {
    "obrigatorio": "Exigência eliminatória: o anúncio pede o requisito como condição para a vaga.",
    "esperado": "Esperado do candidato, mas sem ser declarado como eliminatório: stack ou prática da equipe.",
    "desejavel": "Diferencial: ajuda a candidatura, mas não é exigido.",
    "contexto": "Descreve o trabalho ou a empresa, sem exigir nada do candidato.",
}
_IMPORTANCIAS = {
    "obrigatorio": ImportanciaRequisito.OBRIGATORIO,
    "esperado": ImportanciaRequisito.ESPERADO,
    "desejavel": ImportanciaRequisito.DESEJAVEL,
    "contexto": ImportanciaRequisito.CONTEXTO,
}


class ClassificadorDeImportanciaJevClient(ClassificadorDeImportanciaPort):
    """Uma requisição por vaga: o texto é o estado e cada requisito é uma pergunta."""

    def __init__(self, cliente_jev: ClienteJev | None = None) -> None:
        self._cliente_jev = cliente_jev or ClienteJev()

    def classificar(
        self, descricao_vaga: str, pedidos: Sequence[PedidoDeImportancia]
    ) -> Mapping[str, ClassificacaoDeImportancia]:
        if not pedidos:
            return {}
        perguntas = {
            pedido.id: PerguntaEscolha(
                instrucoes=f"Qual é a importância do requisito '{pedido.nome}' nesta vaga?",
                criterios=_OPCOES,
            )
            for pedido in pedidos
        }
        respostas = self._cliente_jev.avaliar_escolhas(estado=descricao_vaga, perguntas=perguntas)
        return {
            identificador: ClassificacaoDeImportancia(
                importancia=_IMPORTANCIAS[resposta.escolha], confianca=resposta.confianca
            )
            for identificador, resposta in respostas.items()
        }
