"""Adapter OpenAI que melhora o texto de uma responsabilidade ou conquista do candidato."""
from __future__ import annotations

from jobsync.curriculo.adapters.anonimizacao_do_contexto import anonimizar_para_envio
from jobsync.curriculo.adapters.prompt_elucidacao import NOME_IDIOMA, bloco_da_experiencia, bloco_da_vaga
from jobsync.curriculo.adapters.prompt_refino import bloco_refino
from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.melhorador_de_item_port import MelhoradorDeItemPort
from jobsync.curriculo.domain.refino import PedidoRefino
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI

_ERRO_FORMATO = "O modelo devolveu o texto fora do formato esperado."

_PROMPT_SISTEMA = """\
Você melhora o texto de um item de currículo que o candidato está escrevendo. Responda somente em JSON no formato:
{"texto_sugerido": "texto do item"}

Regras:
- Parta do texto do candidato e use somente o que ele informou e o que a experiência já mostra.
- Não acrescente fato, tecnologia, prática nem número que não esteja nessas fontes. Sem número informado,
  não escreva número.
- Responsabilidade: uma frase curta, começando com verbo de ação, sobre o que ele fez ou usou.
- Conquista: uma frase curta, começando com verbo de ação, com o resultado exatamente como ele informou.
- Se o texto for só o nome do requisito (ex.: "code reviews"), transforme-o em uma frase natural que não
  afirme mais do que o nome diz.
- Use os termos da vaga só onde forem verdadeiros; não copie trechos da vaga nem fale dela.
- Escreva como parte do histórico dele, sem mencionar o ATS.
"""

_NOME_DO_ITEM = {
    DestinoDoConteudo.RESPONSABILIDADE: "responsabilidade",
    DestinoDoConteudo.CONQUISTA: "conquista",
}


class MelhoradorDeItemOpenAIClient(MelhoradorDeItemPort):
    def __init__(self, cliente_openai: ClienteOpenAI | None = None) -> None:
        self._cliente_openai = cliente_openai or ClienteOpenAI()

    def melhorar(
        self,
        destino: DestinoDoConteudo,
        texto: str,
        requisito: str,
        experiencia: ExperienciaAdaptada | None,
        contexto: ContextoVaga,
        refino: PedidoRefino,
    ) -> str:
        resposta = self._cliente_openai.solicitar_json(
            prompt_sistema=_PROMPT_SISTEMA,
            prompt_usuario=(
                f"Tipo do item: {_NOME_DO_ITEM[destino]}\n"
                f"Requisito do ATS: {requisito}\n\n"
                f"Texto do candidato:\n{anonimizar_para_envio(texto, contexto)}\n\n"
                f"{bloco_refino(refino, com_vaga=True)}\n\n"
                f"{bloco_da_experiencia(experiencia, contexto)}"
                f"{bloco_da_vaga(contexto)}\n"
                f"Idioma de saída obrigatório: {NOME_IDIOMA.get(contexto.idioma_alvo, contexto.idioma_alvo)}"
            ),
        )
        sugerido = resposta.get("texto_sugerido")
        if not isinstance(sugerido, str) or not sugerido.strip():
            raise ValueError(_ERRO_FORMATO)
        return sugerido.strip()
