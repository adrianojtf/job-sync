"""Adapter (implementa GerarSugestoesAtsPort) que sugere melhorias de ATS Score via IA.

Diferente de AjustadorTextoClient/GerarCartaApresentacaoClient, este adapter não
reescreve nada do candidato — apenas aponta, para cada requisito faltante já
identificado por CalcularAtsScore, o que mudar no currículo (e onde), sem
jamais sugerir afirmar experiência que o candidato não possui.
"""
from __future__ import annotations

from jobsync.ats_score import ResultadoAtsScore
from jobsync.curriculo import Curriculo
from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.gerar_sugestoes_ats_port import GerarSugestoesAtsPort
from jobsync.curriculo.domain.sugestoes_ats import SugestoesAts
from jobsync.vaga import AnaliseVaga, TipoRequisitoTecnico
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.shared_kernel.domain.anonimizador_de_texto import AnonimizadorDeTexto

_PROMPT_SISTEMA = """\
Você é um especialista em otimização de currículos para sistemas de triagem \
automática (ATS - Applicant Tracking Systems). Sua tarefa é sugerir mudanças \
concretas e acionáveis no currículo do candidato para aumentar a aderência a \
uma vaga específica, considerando APENAS os requisitos já identificados como \
faltantes.

Regras obrigatórias:
- NUNCA sugira que o candidato afirme ter uma tecnologia, ferramenta ou \
experiência que não aparece em nenhuma seção do currículo.
- Se o candidato já parece ter experiência relacionada (ex: "containers" mas \
não cita "Docker" explicitamente), sugira tornar isso explícito.
- Se não há nenhuma evidência de relação com o requisito faltante, diga \
claramente que essa é uma lacuna real de experiência, não uma questão de \
redação.
- Seja específico: aponte em qual seção do currículo cada mudança deveria \
ser feita.

Responda ESTRITAMENTE em JSON no formato:
{"ajustes_de_redacao": ["requisito com experiência relacionada no currículo: o que tornar explícito e onde"],
"lacunas": ["requisito sem nenhuma evidência no currículo: lacuna real de experiência"],
"achados": [{"requisito": "nome do requisito", "lacuna_real": false, "destino": "conquista|responsabilidade|contexto|skill", "tipo_evidencia": "resultado|uso", "experiencia": 0}]}

Cada requisito faltante também aparece em "achados", uma vez:
- "lacuna_real" é verdadeiro só quando não há evidência no currículo.
- "destino" é onde o conteúdo cabe numa experiência: "responsabilidade" para quem usou ou aplicou \
algo (padrão); "conquista" só quando há resultado que mudou algo; "contexto" para o cenário da \
empresa ou do time; "skill" quando o requisito é uma tecnologia ou ferramenta.
- "tipo_evidencia" é "resultado" (algo mudou) ou "uso" (algo foi aplicado).
- "experiencia" é o número da experiência listada em que o item mais provavelmente cabe, ou null.

Cada requisito faltante aparece em exatamente uma das listas, começando pelo nome do requisito. Cada item deve ser um tópico independente e autocontido (será exibido
como um item de lista para o candidato), não um parágrafo corrido cobrindo
todos os requisitos juntos.
"""


class GerarSugestoesAtsClient(GerarSugestoesAtsPort):
    """Gera sugestões de melhoria de ATS Score usando GPT-6 Luna."""

    def __init__(self, cliente_openai: ClienteOpenAI | None = None) -> None:
        self._cliente_openai = cliente_openai or ClienteOpenAI()

    @staticmethod
    def _nota_para_prompt(nota: int | None) -> str:
        return "análise inconclusiva" if nota is None else f"{nota}/100"

    def gerar(
        self,
        curriculo: Curriculo,
        analise_vaga: AnaliseVaga,
        resultado_ats: ResultadoAtsScore,
    ) -> tuple[str, ...]:
        return self.gerar_separadas(curriculo, analise_vaga, resultado_ats).todas

    def gerar_separadas(
        self,
        curriculo: Curriculo,
        analise_vaga: AnaliseVaga,
        resultado_ats: ResultadoAtsScore,
        experiencias: tuple[str, ...] = (),
    ) -> SugestoesAts:
        if not resultado_ats.requisitos_faltantes:
            return SugestoesAts(
                ajustes_de_redacao=(
                    "Nenhuma mudança necessária: todos os requisitos explícitos da vaga já aparecem no currículo.",
                )
            )

        anonimizador = AnonimizadorDeTexto.para_nome(
            curriculo.nome_completo, curriculo.email, curriculo.linkedin
        )
        conteudo_curriculo = anonimizador.anonimizar(
            "\n\n".join(f"{secao.titulo}:\n{secao.conteudo}" for secao in curriculo.secoes)
        )
        requisitos_faltantes = ", ".join(r.nome for r in resultado_ats.requisitos_faltantes)
        experiencias_numeradas = (
            "Experiências numeradas (use o número em \"experiencia\"):\n"
            + "\n".join(f"{indice}: {anonimizador.anonimizar(rotulo)}" for indice, rotulo in enumerate(experiencias))
            + "\n\n"
            if experiencias
            else ""
        )

        prompt_usuario = (
            f"Nota atual de ATS Score: {self._nota_para_prompt(resultado_ats.nota)}\n\n"
            f"Requisitos da vaga não encontrados no currículo: {requisitos_faltantes}\n\n"
            f"Currículo do candidato:\n{conteudo_curriculo}\n\n"
            f"{experiencias_numeradas}"
            f"Descrição da vaga:\n{analise_vaga.texto_original}\n\n"
            "Para cada requisito faltante, diga: (1) se há evidência de experiência "
            "relacionada em alguma seção do currículo que poderia ser tornada mais "
            "explícita, e onde; ou (2) se é uma lacuna real de experiência, sem "
            "sugerir invenção de fatos."
        )

        resposta = self._cliente_openai.solicitar_json(
            prompt_sistema=_PROMPT_SISTEMA,
            prompt_usuario=prompt_usuario,
        )
        ajustes = self._normalizar_sugestoes(resposta.get("ajustes_de_redacao") or resposta.get("sugestoes"))
        lacunas = self._normalizar_sugestoes(resposta.get("lacunas"))
        if not ajustes and not lacunas:
            raise ValueError("O modelo não retornou sugestões de melhoria de ATS Score.")

        achados = self._normalizar_achados(resposta.get("achados"), len(experiencias))
        return SugestoesAts(ajustes_de_redacao=ajustes, lacunas=lacunas, achados=achados)

    @staticmethod
    def _normalizar_achados(achados_brutos: object, quantidade_experiencias: int) -> tuple[AchadoAts, ...]:
        """Converte os achados da IA, descartando os que não têm requisito ou não são objetos."""
        if not isinstance(achados_brutos, list):
            return ()
        achados: list[AchadoAts] = []
        for bruto in achados_brutos:
            if not isinstance(bruto, dict) or not str(bruto.get("requisito") or "").strip():
                continue
            achados.append(
                AchadoAts.de_resposta(
                    requisito=str(bruto["requisito"]),
                    lacuna_real=bruto.get("lacuna_real") is True,
                    destino=bruto.get("destino"),
                    tipo_evidencia=bruto.get("tipo_evidencia"),
                    indice_experiencia=bruto.get("experiencia"),
                    quantidade_experiencias=quantidade_experiencias,
                )
            )
        return tuple(achados)

    @staticmethod
    def _normalizar_sugestoes(sugestoes_bruta: object) -> tuple[str, ...]:
        """Normaliza a resposta do modelo para uma tupla de tópicos, tolerando formatos inesperados."""
        if isinstance(sugestoes_bruta, list):
            return tuple(str(item).strip() for item in sugestoes_bruta if str(item).strip())
        if isinstance(sugestoes_bruta, dict):
            return tuple(f"{chave}: {valor}".strip() for chave, valor in sugestoes_bruta.items())
        if sugestoes_bruta:
            texto = str(sugestoes_bruta).strip()
            return (texto,) if texto else ()
        return ()
