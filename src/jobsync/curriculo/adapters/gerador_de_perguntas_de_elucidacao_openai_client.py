"""Adapter OpenAI que pergunta ao candidato só o que falta para resolver um achado do ATS."""
from __future__ import annotations

from jobsync.curriculo.adapters.prompt_elucidacao import bloco_da_experiencia, bloco_da_vaga, bloco_do_achado
from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import LIMITE_DE_PERGUNTAS, PerguntaDeElucidacao
from jobsync.curriculo.domain.elucidacao_ports import GeradorDePerguntasDeElucidacaoPort
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI

_ERRO_FORMATO = "O modelo devolveu as perguntas fora do formato esperado."

_PROMPT_SISTEMA = f"""\
Você ajuda um candidato a melhorar o currículo para uma vaga. O ATS apontou um requisito que o currículo
não mostra bem. Escreva as perguntas que o candidato precisa responder para você poder escrever esse
conteúdo na experiência dele. Responda somente em JSON no formato:
{{"perguntas": [{{"texto": "pergunta", "obrigatoria": true}}]}}

Regras:
- No máximo {LIMITE_DE_PERGUNTAS} perguntas, diretas, sobre o que o candidato fez, sem afirmar nada sobre ele.
- Não pergunte o que a experiência já informa.
- Escreva as perguntas em português do Brasil, qualquer que seja o idioma da vaga.
- Quando o destino for RESPONSABILIDADE, faça primeiro a pergunta obrigatória sobre como ele aplicou ou usou
  o requisito e, por último, uma pergunta opcional ("obrigatoria": false) perguntando se houve um
  resultado mensurável a informar. Nos outros destinos não faça pergunta opcional.
- Para um item sem experiência escolhida, pergunte também em qual experiência ele aconteceu.
"""


class GeradorDePerguntasDeElucidacaoOpenAIClient(GeradorDePerguntasDeElucidacaoPort):
    def __init__(self, cliente_openai: ClienteOpenAI | None = None) -> None:
        self._cliente_openai = cliente_openai or ClienteOpenAI()

    def gerar(
        self, achado: AchadoAts, experiencia: ExperienciaAdaptada | None, contexto: ContextoVaga
    ) -> tuple[PerguntaDeElucidacao, ...]:
        resposta = self._cliente_openai.solicitar_json(
            prompt_sistema=_PROMPT_SISTEMA,
            prompt_usuario=(
                f"{bloco_do_achado(achado)}{bloco_da_experiencia(experiencia, contexto)}{bloco_da_vaga(contexto)}"
            ),
        )
        return self._perguntas(resposta)

    @staticmethod
    def _perguntas(resposta: dict) -> tuple[PerguntaDeElucidacao, ...]:
        itens = resposta.get("perguntas")
        if not isinstance(itens, list):
            raise ValueError(_ERRO_FORMATO)
        perguntas = []
        for item in itens:
            if not isinstance(item, dict) or not isinstance(item.get("texto"), str):
                raise ValueError(_ERRO_FORMATO)
            try:
                perguntas.append(PerguntaDeElucidacao(item["texto"], obrigatoria=item.get("obrigatoria") is not False))
            except ValueError as erro:
                raise ValueError(_ERRO_FORMATO) from erro
        return tuple(perguntas)
