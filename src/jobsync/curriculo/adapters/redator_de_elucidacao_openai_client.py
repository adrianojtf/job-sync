"""Adapter OpenAI que redige os itens do currículo a partir das respostas do candidato."""
from __future__ import annotations

from jobsync.curriculo.adapters.anonimizacao_do_contexto import anonimizar_para_envio
from jobsync.curriculo.adapters.prompt_elucidacao import (
    NOME_IDIOMA,
    bloco_da_experiencia,
    bloco_da_vaga,
    bloco_do_achado,
)
from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import ItemElucidado, RespostaDoCandidato
from jobsync.curriculo.domain.elucidacao_ports import RedatorDeElucidacaoPort
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI

_ERRO_FORMATO = "O modelo devolveu os itens fora do formato esperado."

_PROMPT_SISTEMA = """\
Você escreve conteúdo de currículo a partir do que o candidato respondeu a perguntas sobre um requisito da
vaga. Responda somente em JSON no formato:
{"itens": [{"destino": "responsabilidade|conquista|contexto|skill", "texto": "texto do item", "substitui": null}]}

Regras:
- Use somente o que o candidato informou nas respostas.
- Não acrescente fato, número, resultado, tecnologia ou prática que ele não citou. Sem número informado,
  não escreva número.
- O destino padrão é responsabilidade: uma frase curta, começando com verbo de ação, sobre o que ele fez ou usou.
- Só use conquista quando ele informou um resultado; escreva o resultado exatamente como ele informou.
- Use contexto só para o cenário da empresa, da área ou do time; é um parágrafo curto.
- Use skill para cada tecnologia ou ferramenta que ele disse ter usado, só o nome (ex.: "Kafka").
- Gere somente os itens que as respostas sustentam; não repita o que a experiência já informa.
- Antes de criar uma responsabilidade ou conquista nova, avalie se alguma já listada na experiência pode ser
  editada para incluir o que o candidato respondeu e continuar fazendo sentido: a mesma atividade ou o mesmo
  resultado, só com mais detalhe (ex.: "Manter APIs" com a resposta "usava Kafka" vira "Mantive APIs com
  Kafka"). Se puder, devolva o texto já editado, preservando o que o item dizia, e copie o texto original
  EXATAMENTE em "substitui".
- Se nenhuma responsabilidade ou conquista existente tratar do mesmo assunto, crie um item novo e deixe
  "substitui" nulo. Nunca una atividades diferentes em um item só para evitar criar outro.
- "substitui" só vale para responsabilidade e conquista; em contexto e skill, deixe nulo.
- Não mencione a vaga, o ATS nem as perguntas; escreva como parte do histórico dele.
"""


class RedatorDeElucidacaoOpenAIClient(RedatorDeElucidacaoPort):
    def __init__(self, cliente_openai: ClienteOpenAI | None = None) -> None:
        self._cliente_openai = cliente_openai or ClienteOpenAI()

    def redigir(
        self,
        achado: AchadoAts,
        experiencia: ExperienciaAdaptada | None,
        respostas: tuple[RespostaDoCandidato, ...],
        contexto: ContextoVaga,
    ) -> tuple[ItemElucidado, ...]:
        resposta = self._cliente_openai.solicitar_json(
            prompt_sistema=_PROMPT_SISTEMA,
            prompt_usuario=(
                f"{bloco_do_achado(achado)}{bloco_da_experiencia(experiencia, contexto)}"
                f"{self._respostas(respostas, contexto)}"
                f"{bloco_da_vaga(contexto)}\n"
                f"Idioma de saída obrigatório: {NOME_IDIOMA.get(contexto.idioma_alvo, contexto.idioma_alvo)}"
            ),
        )
        return self._itens(resposta)

    @staticmethod
    def _respostas(respostas: tuple[RespostaDoCandidato, ...], contexto: ContextoVaga) -> str:
        texto = "\n".join(f"Pergunta: {r.pergunta}\nResposta: {r.resposta}\n" for r in respostas)
        return "Respostas do candidato:\n" + anonimizar_para_envio(texto, contexto) + "\n"

    @staticmethod
    def _itens(resposta: dict) -> tuple[ItemElucidado, ...]:
        brutos = resposta.get("itens")
        if not isinstance(brutos, list):
            raise ValueError(_ERRO_FORMATO)
        itens = []
        for bruto in brutos:
            if not isinstance(bruto, dict) or not isinstance(bruto.get("texto"), str):
                continue
            try:
                destino = DestinoDoConteudo(str(bruto.get("destino", "")).strip().lower())
                substitui = bruto.get("substitui")
                itens.append(ItemElucidado(destino, bruto["texto"], substitui if isinstance(substitui, str) else None))
            except ValueError:
                continue
        if not itens:
            raise ValueError(_ERRO_FORMATO)
        return tuple(itens)
