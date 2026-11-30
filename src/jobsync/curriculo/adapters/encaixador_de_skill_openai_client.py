"""Adapter OpenAI que propõe onde uma tecnologia cabe em uma responsabilidade existente."""
from __future__ import annotations

from jobsync.curriculo.adapters.anonimizacao_do_contexto import anonimizar_para_envio
from jobsync.curriculo.adapters.prompt_contexto_vaga import linha_cargo_alvo
from jobsync.curriculo.domain.adicao_de_skill import ExperienciaParaEncaixe, PropostaDeEncaixe
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.encaixador_de_skill_port import EncaixadorDeSkillPort
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI

_ERRO_FORMATO = "O modelo devolveu as propostas fora do formato esperado."

_PROMPT_SISTEMA = """\
Você ajuda um candidato a incluir uma tecnologia que ele usou nas responsabilidades já escritas de suas
experiências. Para cada experiência, escolha a responsabilidade em que a tecnologia cabe naturalmente e
reescreva-a incluindo a tecnologia. Responda somente em JSON no formato:
{"propostas": [{"experiencia": 0, "responsabilidade": 1, "reescrita": "texto reescrito"}]}

Regras:
- No máximo uma responsabilidade por experiência; use o número da experiência e o da responsabilidade listados.
- Mantenha todas as palavras do original, na mesma ordem, e acrescente somente a tecnologia e poucas
  palavras de ligação.
- Não acrescente número, resultado, cliente, prazo nem outra tecnologia.
- Se nenhuma responsabilidade da experiência comportar a tecnologia, devolva "responsabilidade": null e
  "reescrita": null para ela. Não invente uma responsabilidade nova.
- Escreva a reescrita no mesmo idioma do original.
"""


class EncaixadorDeSkillOpenAIClient(EncaixadorDeSkillPort):
    def __init__(self, cliente_openai: ClienteOpenAI | None = None) -> None:
        self._cliente_openai = cliente_openai or ClienteOpenAI()

    def propor(
        self, skill: str, experiencias: tuple[ExperienciaParaEncaixe, ...], contexto: ContextoVaga
    ) -> tuple[PropostaDeEncaixe, ...]:
        resposta = self._cliente_openai.solicitar_json(
            prompt_sistema=_PROMPT_SISTEMA,
            prompt_usuario=(
                f"Skill a incluir: {skill}\n\n"
                f"{anonimizar_para_envio(self._experiencias(experiencias), contexto)}\n\n"
                f"{linha_cargo_alvo(contexto)}"
            ),
        )
        return self._propostas(resposta, experiencias)

    @staticmethod
    def _experiencias(experiencias: tuple[ExperienciaParaEncaixe, ...]) -> str:
        blocos = []
        for experiencia in experiencias:
            linhas = [f"Experiência {experiencia.indice}: {experiencia.cargo} - {experiencia.empresa}"]
            linhas += [f"[{posicao}] {texto}" for posicao, texto in enumerate(experiencia.responsabilidades)]
            blocos.append("\n".join(linhas))
        return "\n\n".join(blocos)

    @staticmethod
    def _propostas(resposta: dict, experiencias: tuple[ExperienciaParaEncaixe, ...]) -> tuple[PropostaDeEncaixe, ...]:
        itens = resposta.get("propostas")
        if not isinstance(itens, list) or not all(isinstance(item, dict) for item in itens):
            raise ValueError(_ERRO_FORMATO)
        por_indice = {experiencia.indice: experiencia for experiencia in experiencias}
        propostas = []
        for item in itens:
            experiencia = por_indice.get(item.get("experiencia"))
            posicao = item.get("responsabilidade")
            reescrita = item.get("reescrita")
            if (
                experiencia is None
                or not isinstance(posicao, int)
                or isinstance(posicao, bool)
                or not 0 <= posicao < len(experiencia.responsabilidades)
                or not isinstance(reescrita, str)
                or not reescrita.strip()
            ):
                continue
            propostas.append(
                PropostaDeEncaixe(experiencia.indice, posicao, experiencia.responsabilidades[posicao], reescrita)
            )
        return tuple(propostas)
