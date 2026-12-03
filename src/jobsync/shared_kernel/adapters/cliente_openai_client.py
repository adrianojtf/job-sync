"""Cliente compartilhado para chamadas JSON à API OpenAI."""
from __future__ import annotations

import json
import math
import os
from typing import Any

from jobsync.shared_kernel.adapters.variaveis_de_ambiente import ler_decimal_positivo, ler_inteiro
from jobsync.shared_kernel.domain.medicao_de_etapa import medir_etapa

MODELO_PADRAO = "gpt-6-luna"
TIMEOUT_PADRAO_S = 120.0
RETRIES_PADRAO = 2


def _validar_timeout(valor: Any) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor) or valor <= 0:
        raise ValueError("O timeout do cliente OpenAI deve ser um número de segundos maior que zero.")
    return float(valor)


def _validar_retries(valor: Any) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ValueError("O número de retries do cliente OpenAI deve ser um inteiro maior ou igual a zero.")
    return valor


def _timeout_do_ambiente() -> float:
    return ler_decimal_positivo(os.environ, "OPENAI_TIMEOUT_S", padrao=TIMEOUT_PADRAO_S)


def _retries_do_ambiente() -> int:
    return ler_inteiro(os.environ, "OPENAI_MAX_RETRIES", padrao=RETRIES_PADRAO, minimo=0)


class ClienteOpenAI:
    """Encapsula chamadas à Responses API e parsing de respostas JSON."""

    def __init__(
        self,
        chave_api: str | None = None,
        modelo: str | None = None,
        cliente: Any | None = None,
        timeout_s: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        self._modelo = modelo or os.getenv("OPENAI_MODEL") or MODELO_PADRAO
        if cliente is not None:
            self._cliente = cliente
            return

        chave = chave_api or os.getenv("OPENAI_API_KEY")
        if not chave:
            raise ValueError(
                "OPENAI_API_KEY não configurada. Defina a variável de ambiente "
                "ou configure um cliente OpenAI."
            )

        try:
            from openai import OpenAI
        except ImportError as erro:
            raise RuntimeError("O SDK openai não está instalado.") from erro

        self._cliente = OpenAI(
            api_key=chave,
            timeout=_validar_timeout(timeout_s) if timeout_s is not None else _timeout_do_ambiente(),
            max_retries=_validar_retries(max_retries) if max_retries is not None else _retries_do_ambiente(),
        )

    def solicitar_json(self, prompt_sistema: str, prompt_usuario: str) -> dict:
        """Envia prompts e retorna a resposta JSON parseada."""
        try:
            with medir_etapa("chamada_openai", modelo=self._modelo):
                resposta = self._cliente.responses.create(
                    model=self._modelo,
                    input=[
                        {
                            "role": "system",
                            "content": [{"type": "input_text", "text": prompt_sistema}],
                        },
                        {
                            "role": "user",
                            "content": [{"type": "input_text", "text": prompt_usuario}],
                        },
                    ],
                    text={"format": {"type": "json_object"}},
                )
        except Exception as erro:
            raise RuntimeError("Falha ao solicitar resposta à API OpenAI.") from erro

        try:
            return json.loads(resposta.output_text)
        except (json.JSONDecodeError, TypeError) as erro:
            raise ValueError(f"Resposta do modelo não é um JSON válido: {erro}") from erro
