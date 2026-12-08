"""Adapter (implementa GerarSugestoesAtsPort) que sugere melhorias de ATS Score via IA.

Diferente de AjustadorTextoClient/GerarCartaApresentacaoClient, este adapter não
reescreve nada do candidato — apenas aponta, para cada requisito faltante já
identificado por CalcularAtsScore, o que mudar no currículo (e onde), sem
jamais sugerir afirmar experiência que o candidato não possui.
"""
from __future__ import annotations

from collections.abc import Sequence

from jobsync.ats_score import ResultadoAtsScore
from jobsync.curriculo import Curriculo
from jobsync.curriculo.domain.achado_ats import AchadoAts
from jobsync.curriculo.domain.gerar_sugestoes_ats_port import GerarSugestoesAtsPort
from jobsync.curriculo.domain.sugestoes_ats import SugestoesAts
from jobsync.vaga import AnaliseVaga, RequisitoTecnico, TipoRequisitoTecnico
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.shared_kernel.domain.anonimizador_de_texto import AnonimizadorDeTexto
from jobsync.shared_kernel.domain.executor_de_tarefas_port import ExecutorDeTarefas, ExecutorSequencial
from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa

TAMANHO_LOTE_PADRAO = 7
LIMIAR_LOTES_PADRAO = 8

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

Agrupamento: requisitos faltantes que cabem no mesmo texto do currículo, ou seja, na mesma \
responsabilidade principal, formam um único tópico, e o tópico começa listando todos os nomes \
(ex: "RAG, MCP e agentes de IA: explicite onde você construiu soluções de IA generativa na \
experiência X"). Agrupe só requisitos do mesmo tipo de lista (todos ajustes de redação ou todas \
lacunas) e que caibam na mesma experiência. Requisitos de responsabilidades diferentes ficam em \
tópicos separados. Mesmo agrupados, cada requisito segue com o seu próprio item em "achados".

Cada requisito faltante aparece em exatamente uma das listas, dentro de um tópico que começa pelo \
nome do requisito (ou dos requisitos agrupados). Cada item deve ser um tópico independente e \
autocontido (será exibido como um item de lista para o candidato), não um parágrafo corrido \
cobrindo todos os requisitos juntos.
"""


def _eh_inteiro(valor: object) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


class GerarSugestoesAtsClient(GerarSugestoesAtsPort):
    """Gera sugestões de melhoria de ATS Score usando GPT-6 Luna."""

    def __init__(
        self,
        cliente_openai: ClienteOpenAI | None = None,
        executor: ExecutorDeTarefas | None = None,
        tamanho_lote: int = 0,
        limiar_lotes: int = LIMIAR_LOTES_PADRAO,
    ) -> None:
        if not _eh_inteiro(tamanho_lote) or tamanho_lote < 0:
            raise ValueError("O tamanho do lote de sugestões de ATS deve ser um inteiro maior ou igual a 0.")
        if not _eh_inteiro(limiar_lotes) or limiar_lotes < 1:
            raise ValueError("O limiar de lotes de sugestões de ATS deve ser um inteiro maior ou igual a 1.")
        self._cliente_openai = cliente_openai or ClienteOpenAI()
        self._executor = executor or ExecutorSequencial()
        self._tamanho_lote = tamanho_lote
        self._limiar_lotes = limiar_lotes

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
        experiencias_numeradas = (
            "Experiências numeradas (use o número em \"experiencia\"):\n"
            + "\n".join(f"{indice}: {anonimizador.anonimizar(rotulo)}" for indice, rotulo in enumerate(experiencias))
            + "\n\n"
            if experiencias
            else ""
        )

        lotes = self._dividir_em_lotes(resultado_ats.requisitos_faltantes)
        tarefas = [
            self._tarefa_do_lote(
                indice,
                len(lotes),
                lote,
                resultado_ats,
                conteudo_curriculo,
                experiencias_numeradas,
                analise_vaga,
                len(experiencias),
            )
            for indice, lote in enumerate(lotes, start=1)
        ]
        resultados = self._executor.executar_todas(tarefas)
        return self._reunir(resultados)

    def _dividir_em_lotes(self, requisitos: Sequence[RequisitoTecnico]) -> list[list[RequisitoTecnico]]:
        if self._tamanho_lote == 0 or len(requisitos) <= self._limiar_lotes:
            return [list(requisitos)]
        lotes: list[list[RequisitoTecnico]] = []
        atual: list[RequisitoTecnico] = []
        for unidade in self._unidades_indivisiveis(requisitos):
            if atual and len(atual) + len(unidade) > self._tamanho_lote:
                lotes.append(atual)
                atual = []
            atual.extend(unidade)
        lotes.append(atual)
        return lotes

    @staticmethod
    def _unidades_indivisiveis(requisitos: Sequence[RequisitoTecnico]) -> list[list[RequisitoTecnico]]:
        """Agrupa as alternativas do mesmo grupo; cada requisito sem grupo é uma unidade."""
        unidades: list[list[RequisitoTecnico]] = []
        por_grupo: dict[str, list[RequisitoTecnico]] = {}
        for requisito in requisitos:
            if requisito.grupo is None:
                unidades.append([requisito])
                continue
            chave = requisito.grupo.strip().casefold()
            if chave not in por_grupo:
                por_grupo[chave] = []
                unidades.append(por_grupo[chave])
            por_grupo[chave].append(requisito)
        return unidades

    def _tarefa_do_lote(
        self,
        indice: int,
        total: int,
        requisitos: list[RequisitoTecnico],
        resultado_ats: ResultadoAtsScore,
        conteudo_curriculo: str,
        experiencias_numeradas: str,
        analise_vaga: AnaliseVaga,
        quantidade_experiencias: int,
    ):
        prompt_usuario = (
            f"Nota atual de ATS Score: {self._nota_para_prompt(resultado_ats.nota)}\n\n"
            f"Requisitos da vaga não encontrados no currículo: {', '.join(r.nome for r in requisitos)}\n\n"
            f"Currículo do candidato:\n{conteudo_curriculo}\n\n"
            f"{experiencias_numeradas}"
            f"Descrição da vaga:\n{analise_vaga.texto_original}\n\n"
            "Para cada requisito faltante, diga: (1) se há evidência de experiência "
            "relacionada em alguma seção do currículo que poderia ser tornada mais "
            "explícita, e onde; ou (2) se é uma lacuna real de experiência, sem "
            "sugerir invenção de fatos. Agrupe em um único tópico os requisitos que "
            "cabem na mesma responsabilidade principal."
        )

        def executar() -> SugestoesAts:
            with medir_etapa("gerar_sugestoes_ats", lote=f"{indice}/{total}", requisitos=len(requisitos)):
                resposta = self._cliente_openai.solicitar_json(
                    prompt_sistema=_PROMPT_SISTEMA,
                    prompt_usuario=prompt_usuario,
                )
            ajustes = self._normalizar_sugestoes(resposta.get("ajustes_de_redacao") or resposta.get("sugestoes"))
            lacunas = self._normalizar_sugestoes(resposta.get("lacunas"))
            if not ajustes and not lacunas:
                raise ValueError("O modelo não retornou sugestões de melhoria de ATS Score.")
            achados = self._normalizar_achados(resposta.get("achados"), quantidade_experiencias)
            return SugestoesAts(ajustes_de_redacao=ajustes, lacunas=lacunas, achados=achados)

        return executar

    @staticmethod
    def _reunir(parciais: Sequence[SugestoesAts]) -> SugestoesAts:
        if len(parciais) == 1:
            return parciais[0]
        achados: dict[str, AchadoAts] = {}
        for parcial in parciais:
            for achado in parcial.achados:
                achados.setdefault(achado.requisito, achado)
        return SugestoesAts(
            ajustes_de_redacao=tuple(a for parcial in parciais for a in parcial.ajustes_de_redacao),
            lacunas=tuple(l for parcial in parciais for l in parcial.lacunas),
            achados=tuple(achados.values()),
        )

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
