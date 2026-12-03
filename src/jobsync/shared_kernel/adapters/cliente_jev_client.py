"""Cliente compartilhado para decisões estruturadas do Jev."""
from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Callable

from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa
from jobsync.shared_kernel.domain.score_avaliacao import ResultadoDimensaoAvaliacao

MODELO_PADRAO = "jev-1.14.0"
LIMITE_DE_OPCOES = 255


@dataclass(frozen=True)
class PerguntaScore:
    instrucoes: str
    criterios: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.instrucoes, str) or not self.instrucoes.strip():
            raise ValueError("As instruções da pergunta de score são obrigatórias.")
        if len(self.criterios) != 5 or any(
            not isinstance(criterio, str) or not criterio.strip()
            for criterio in self.criterios
        ):
            raise ValueError("A rubrica deve conter exatamente cinco níveis não vazios.")


@dataclass(frozen=True)
class RespostaScoreJev:
    pontuacao: float
    probabilidades: Mapping[int | str, float]
    confianca: float
    legenda: Mapping[int | str, str]

    def normalizar(self) -> ResultadoDimensaoAvaliacao:
        return ResultadoDimensaoAvaliacao.normalizar(
            pontuacao_ordinal=self.pontuacao,
            probabilidades=self.probabilidades,
            legenda=self.legenda,
            confianca=self.confianca,
        )


@dataclass(frozen=True)
class PerguntaEscolha:
    """Pergunta Choice: escolher uma opção de um conjunto fixo, cada uma com sua descrição."""

    instrucoes: str
    criterios: Mapping[str, str]

    def __post_init__(self) -> None:
        if not isinstance(self.instrucoes, str) or not self.instrucoes.strip():
            raise ValueError("As instruções da pergunta de escolha são obrigatórias.")
        if not 2 <= len(self.criterios) <= LIMITE_DE_OPCOES:
            raise ValueError(f"A pergunta de escolha deve ter entre 2 e {LIMITE_DE_OPCOES} opções.")
        for opcao, descricao in self.criterios.items():
            if not isinstance(opcao, str) or not opcao.strip():
                raise ValueError("O nome de cada opção da pergunta de escolha é obrigatório.")
            if not isinstance(descricao, str) or not descricao.strip():
                raise ValueError("Cada opção da pergunta de escolha deve ter uma descrição não vazia.")


@dataclass(frozen=True)
class RespostaEscolhaJev:
    escolha: str
    probabilidades: Mapping[str, float]
    confianca: float


@dataclass(frozen=True)
class PerguntaNoul:
    """Pergunta Noul: a afirmação é verdadeira? Os critérios de sim e não são opcionais."""

    instrucoes: str
    criterio_verdadeiro: str | None = None
    criterio_falso: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.instrucoes, str) or not self.instrucoes.strip():
            raise ValueError("As instruções da pergunta Noul são obrigatórias.")
        if (self.criterio_verdadeiro is None) != (self.criterio_falso is None):
            raise ValueError("Informe os dois critérios da pergunta Noul ou nenhum.")


@dataclass(frozen=True)
class RespostasJev:
    scores: dict[str, RespostaScoreJev]
    escolhas: dict[str, RespostaEscolhaJev]
    nouls: dict[str, float]


class ClienteJev:
    """Encapsula criação de perguntas Score e chamadas ao SDK TypeSafe."""

    def __init__(
        self,
        chave_api: str | None = None,
        modelo: str | None = None,
        cliente: Any | None = None,
        fabrica_score: Callable[..., Any] | None = None,
        fabrica_escolha: Callable[..., Any] | None = None,
        fabrica_noul: Callable[..., Any] | None = None,
        fabrica_criterios_noul: Callable[..., Any] | None = None,
    ) -> None:
        self._modelo = modelo or os.getenv("TYPESAFE_MODEL") or MODELO_PADRAO
        self._fabrica_score = fabrica_score
        self._fabrica_escolha = fabrica_escolha
        self._fabrica_noul = fabrica_noul
        self._fabrica_criterios_noul = fabrica_criterios_noul
        if cliente is not None:
            self._cliente = cliente
            return

        chave = chave_api or os.getenv("TYPESAFE_API_KEY")
        if not chave:
            raise ValueError("TYPESAFE_API_KEY não configurada.")

        try:
            from typesafe_sdk import Score, TypeSafeClient
        except ImportError as erro:
            raise RuntimeError("O SDK typesafe-sdk não está instalado.") from erro

        try:
            self._cliente = TypeSafeClient(api_key=chave, model=self._modelo)
        except Exception as erro:
            raise RuntimeError("Falha ao configurar o cliente Jev.") from erro
        self._fabrica_score = Score

    def avaliar_scores(
        self,
        estado: str | dict[str, Any],
        perguntas: Mapping[str, PerguntaScore],
    ) -> dict[str, RespostaScoreJev]:
        if not perguntas:
            raise ValueError("É necessário informar pelo menos uma pergunta de score.")
        if any(not nome.strip() for nome in perguntas):
            raise ValueError("O nome de cada pergunta de score é obrigatório.")
        return self.avaliar(estado, scores=perguntas).scores

    def avaliar_escolhas(
        self,
        estado: str | dict[str, Any],
        perguntas: Mapping[str, PerguntaEscolha],
    ) -> dict[str, RespostaEscolhaJev]:
        if not perguntas:
            raise ValueError("É necessário informar pelo menos uma pergunta de escolha.")
        return self.avaliar(estado, escolhas=perguntas).escolhas

    def avaliar_nouls(
        self,
        estado: str | dict[str, Any],
        perguntas: Mapping[str, PerguntaNoul],
    ) -> dict[str, float]:
        if not perguntas:
            raise ValueError("É necessário informar pelo menos uma pergunta Noul.")
        return self.avaliar(estado, nouls=perguntas).nouls

    def avaliar(
        self,
        estado: str | dict[str, Any],
        *,
        scores: Mapping[str, PerguntaScore] | None = None,
        escolhas: Mapping[str, PerguntaEscolha] | None = None,
        nouls: Mapping[str, PerguntaNoul] | None = None,
    ) -> RespostasJev:
        """Envia perguntas de tipos diferentes sobre o mesmo estado em uma única requisição."""
        scores, escolhas, nouls = scores or {}, escolhas or {}, nouls or {}
        if not (scores or escolhas or nouls):
            raise ValueError("É necessário informar pelo menos uma pergunta.")
        nomes = [*scores, *escolhas, *nouls]
        if any(not nome.strip() for nome in nomes):
            raise ValueError("O nome de cada pergunta é obrigatório.")
        if len(set(nomes)) != len(nomes):
            raise ValueError("Há nome de pergunta repetido entre os tipos de pergunta.")

        perguntas_sdk = {
            **self._montar_scores(scores),
            **self._montar_escolhas(escolhas),
            **self._montar_nouls(nouls),
        }
        try:
            with medir_etapa("chamada_jev", modelo=self._modelo, perguntas=len(perguntas_sdk)):
                resposta = self._cliente.system_one(state=estado, questions=perguntas_sdk)
        except Exception as erro:
            raise RuntimeError("Falha ao consultar o Jev.") from erro

        return RespostasJev(
            scores=self._ler_scores(resposta, scores),
            escolhas=self._ler_escolhas(resposta, escolhas),
            nouls=self._ler_nouls(resposta, nouls),
        )

    def _montar_scores(self, perguntas: Mapping[str, PerguntaScore]) -> dict[str, Any]:
        if not perguntas:
            return {}
        fabrica = self._fabrica_score or self._obter_fabrica_score()
        return {
            nome: fabrica(instructions=pergunta.instrucoes, criteria=list(pergunta.criterios))
            for nome, pergunta in perguntas.items()
        }

    def _montar_escolhas(self, perguntas: Mapping[str, PerguntaEscolha]) -> dict[str, Any]:
        if not perguntas:
            return {}
        fabrica = self._fabrica_escolha or self._obter_fabrica_do_sdk("Choice")
        return {
            nome: fabrica(instructions=pergunta.instrucoes, criteria=dict(pergunta.criterios))
            for nome, pergunta in perguntas.items()
        }

    def _montar_nouls(self, perguntas: Mapping[str, PerguntaNoul]) -> dict[str, Any]:
        if not perguntas:
            return {}
        fabrica = self._fabrica_noul or self._obter_fabrica_do_sdk("Noul")
        fabrica_criterios = self._fabrica_criterios_noul
        montadas: dict[str, Any] = {}
        for nome, pergunta in perguntas.items():
            criterios = None
            if pergunta.criterio_verdadeiro is not None:
                fabrica_criterios = fabrica_criterios or self._obter_fabrica_do_sdk("NoulCriteria")
                criterios = fabrica_criterios(
                    true=pergunta.criterio_verdadeiro, false=pergunta.criterio_falso
                )
            montadas[nome] = fabrica(instructions=pergunta.instrucoes, criteria=criterios)
        return montadas

    def _ler_scores(self, resposta: Any, perguntas: Mapping[str, PerguntaScore]) -> dict[str, RespostaScoreJev]:
        if not perguntas:
            return {}
        try:
            respostas_sdk = resposta.scores
            if not isinstance(respostas_sdk, Mapping):
                raise ValueError("A resposta de scores do Jev não é um mapeamento.")
            return {nome: self._mapear_resposta(respostas_sdk[nome]) for nome in perguntas}
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as erro:
            raise ValueError("Resposta de score inválida recebida do Jev.") from erro

    def _ler_escolhas(
        self, resposta: Any, perguntas: Mapping[str, PerguntaEscolha]
    ) -> dict[str, RespostaEscolhaJev]:
        if not perguntas:
            return {}
        try:
            respostas_sdk = resposta.choices
            if not isinstance(respostas_sdk, Mapping):
                raise ValueError("A resposta de escolhas do Jev não é um mapeamento.")
            return {
                nome: self._mapear_escolha(respostas_sdk[nome], pergunta)
                for nome, pergunta in perguntas.items()
            }
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as erro:
            raise ValueError("Resposta de escolha inválida recebida do Jev.") from erro

    def _ler_nouls(self, resposta: Any, perguntas: Mapping[str, PerguntaNoul]) -> dict[str, float]:
        if not perguntas:
            return {}
        try:
            respostas_sdk = resposta.nouls
            if not isinstance(respostas_sdk, Mapping):
                raise ValueError("A resposta Noul do Jev não é um mapeamento.")
            return {nome: self._mapear_noul(respostas_sdk[nome]) for nome in perguntas}
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as erro:
            raise ValueError("Resposta Noul inválida recebida do Jev.") from erro

    @staticmethod
    def _mapear_escolha(resposta: Any, pergunta: PerguntaEscolha) -> RespostaEscolhaJev:
        escolha = str(resposta.choice)
        if escolha not in pergunta.criterios:
            raise ValueError("A escolha do Jev não é uma das opções da pergunta.")
        confianca = float(resposta.confidence)
        probabilidades = {str(opcao): float(valor) for opcao, valor in resposta.probabilities.items()}
        if not math.isfinite(confianca) or not 0 <= confianca <= 1:
            raise ValueError("A confiança do Jev deve estar entre 0 e 1.")
        if any(not math.isfinite(valor) or not 0 <= valor <= 1 for valor in probabilidades.values()):
            raise ValueError("As probabilidades do Jev devem estar entre 0 e 1.")
        return RespostaEscolhaJev(escolha=escolha, probabilidades=probabilidades, confianca=confianca)

    @staticmethod
    def _mapear_noul(resposta: Any) -> float:
        valor = float(resposta.noul)
        if not math.isfinite(valor) or not 0 <= valor <= 1:
            raise ValueError("O valor Noul do Jev deve estar entre 0 e 1.")
        return valor

    @staticmethod
    def _obter_fabrica_do_sdk(nome: str) -> Callable[..., Any]:
        try:
            import typesafe_sdk
        except ImportError as erro:
            raise RuntimeError("O SDK typesafe-sdk não está instalado.") from erro
        return getattr(typesafe_sdk, nome)

    @staticmethod
    def _obter_fabrica_score() -> Callable[..., Any]:
        try:
            from typesafe_sdk import Score
        except ImportError as erro:
            raise RuntimeError("O SDK typesafe-sdk não está instalado.") from erro
        return Score

    @staticmethod
    def _mapear_resposta(resposta: Any) -> RespostaScoreJev:
        pontuacao = float(resposta.score)
        confianca = float(resposta.confidence)
        probabilidades = {
            int(nivel): float(probabilidade)
            for nivel, probabilidade in resposta.probabilities.items()
        }
        legenda = {
            int(nivel): rotulo
            for nivel, rotulo in resposta.legend.items()
        }
        if not math.isfinite(pontuacao) or not math.isfinite(confianca):
            raise ValueError("A resposta numérica do Jev deve ser finita.")
        return RespostaScoreJev(
            pontuacao=pontuacao,
            probabilidades=probabilidades,
            confianca=confianca,
            legenda=legenda,
        )
