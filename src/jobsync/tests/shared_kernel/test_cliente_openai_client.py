import os
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from jobsync.shared_kernel.adapters.cliente_openai_client import (
    MODELO_PADRAO,
    ClienteOpenAI,
)


class ResponsesFake:
    def __init__(self, output_text: str | None = None, erro: Exception | None = None):
        self.output_text = output_text
        self.erro = erro
        self.argumentos: dict | None = None

    def create(self, **argumentos):
        self.argumentos = argumentos
        if self.erro is not None:
            raise self.erro
        return SimpleNamespace(output_text=self.output_text)


class OpenAIFake:
    def __init__(self, responses: ResponsesFake):
        self.responses = responses


class TestClienteOpenAI:
    def test_solicitar_json_usa_modelo_e_modo_json(self):
        responses = ResponsesFake('{"resultado": "ok"}')
        cliente = ClienteOpenAI(modelo="gpt-test", cliente=OpenAIFake(responses))

        resposta = cliente.solicitar_json("sistema", "usuario")

        assert resposta == {"resultado": "ok"}
        assert responses.argumentos is not None
        assert responses.argumentos["model"] == "gpt-test"
        assert responses.argumentos["text"] == {"format": {"type": "json_object"}}
        assert responses.argumentos["input"][0]["role"] == "system"
        assert responses.argumentos["input"][1]["role"] == "user"

    def test_usa_modelo_configurado_no_ambiente(self):
        responses = ResponsesFake('{"resultado": "ok"}')
        with patch.dict(os.environ, {"OPENAI_MODEL": "gpt-configurado"}):
            cliente = ClienteOpenAI(cliente=OpenAIFake(responses))

            cliente.solicitar_json("sistema", "usuario")

        assert responses.argumentos["model"] == "gpt-configurado"

    def test_usa_modelo_padrao_quando_nao_configurado(self):
        responses = ResponsesFake('{"resultado": "ok"}')
        with patch.dict(os.environ):
            os.environ.pop("OPENAI_MODEL", None)
            cliente = ClienteOpenAI(cliente=OpenAIFake(responses))

            cliente.solicitar_json("sistema", "usuario")

        assert responses.argumentos["model"] == MODELO_PADRAO

    def test_resposta_json_invalida_gera_value_error(self):
        cliente = ClienteOpenAI(cliente=OpenAIFake(ResponsesFake("não é JSON")))

        with pytest.raises(ValueError, match="Resposta do modelo não é um JSON válido"):
            cliente.solicitar_json("sistema", "usuario")

    def test_falha_da_api_e_traduzida_sem_expor_detalhes(self):
        cliente = ClienteOpenAI(
            cliente=OpenAIFake(ResponsesFake(erro=RuntimeError("segredo interno")))
        )

        with pytest.raises(RuntimeError, match="Falha ao solicitar resposta à API OpenAI") as erro:
            cliente.solicitar_json("sistema", "usuario")

        assert "segredo interno" not in str(erro.value)

    def test_chave_api_e_obrigatoria_sem_cliente_injetado(self):
        with patch.dict(os.environ):
            os.environ.pop("OPENAI_API_KEY", None)

            with pytest.raises(ValueError, match="OPENAI_API_KEY"):
                ClienteOpenAI()

    def test_cria_cliente_sdk_com_chave_do_ambiente(self):
        chaves_recebidas = []

        class OpenAISDKFake:
            def __init__(self, api_key: str, **_):
                chaves_recebidas.append(api_key)

        sdk = SimpleNamespace(OpenAI=OpenAISDKFake)
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch.dict(sys.modules, {"openai": sdk}):
                ClienteOpenAI()

        assert chaves_recebidas == ["test-key"]


class _SdkFake:
    def __init__(self):
        self.argumentos: dict = {}
        sdk = self

        class OpenAI:
            def __init__(self, **argumentos):
                sdk.argumentos = argumentos

        self.modulo = SimpleNamespace(OpenAI=OpenAI)


def _criar_com_sdk_fake(ambiente: dict[str, str], **argumentos) -> dict:
    sdk = _SdkFake()
    with patch.dict(os.environ):
        os.environ.pop("OPENAI_TIMEOUT_S", None)
        os.environ.pop("OPENAI_MAX_RETRIES", None)
        os.environ.update({"OPENAI_API_KEY": "test-key", **ambiente})
        with patch.dict(sys.modules, {"openai": sdk.modulo}):
            ClienteOpenAI(**argumentos)
    return sdk.argumentos


class TestClienteOpenAITimeoutERetries:
    def test_repassa_ao_sdk_o_timeout_e_os_retries_padrao(self):
        argumentos = _criar_com_sdk_fake({})

        assert argumentos == {"api_key": "test-key", "timeout": 120.0, "max_retries": 2}

    def test_repassa_ao_sdk_o_timeout_e_os_retries_informados(self):
        argumentos = _criar_com_sdk_fake({}, timeout_s=30, max_retries=0)

        assert argumentos["timeout"] == 30.0
        assert argumentos["max_retries"] == 0

    def test_le_timeout_e_retries_do_ambiente(self):
        argumentos = _criar_com_sdk_fake({"OPENAI_TIMEOUT_S": "45.5", "OPENAI_MAX_RETRIES": "4"})

        assert argumentos["timeout"] == 45.5
        assert argumentos["max_retries"] == 4

    @pytest.mark.parametrize("timeout", [0, -1, float("inf"), float("nan"), "abc"])
    def test_timeout_invalido_gera_erro_claro(self, timeout):
        with pytest.raises(ValueError, match="timeout"):
            _criar_com_sdk_fake({}, timeout_s=timeout)

    @pytest.mark.parametrize("retries", [-1, 1.5, "x", True])
    def test_retries_invalidos_geram_erro_claro(self, retries):
        with pytest.raises(ValueError, match="retries"):
            _criar_com_sdk_fake({}, max_retries=retries)

    def test_timeout_invalido_no_ambiente_nomeia_a_variavel(self):
        with pytest.raises(ValueError, match="OPENAI_TIMEOUT_S"):
            _criar_com_sdk_fake({"OPENAI_TIMEOUT_S": "rápido"})

    def test_retries_invalidos_no_ambiente_nomeiam_a_variavel(self):
        with pytest.raises(ValueError, match="OPENAI_MAX_RETRIES"):
            _criar_com_sdk_fake({"OPENAI_MAX_RETRIES": "-3"})


class TestClienteOpenAIMedicao:
    def test_mede_a_chamada_sem_expor_o_conteudo_dos_prompts(self, caplog):
        import logging

        cliente = ClienteOpenAI(modelo="gpt-test", cliente=OpenAIFake(ResponsesFake('{"a": 1}')))

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            cliente.solicitar_json("sistema secreto", "dado pessoal do usuario")

        (mensagem,) = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao"]
        assert mensagem.startswith("etapa=chamada_openai duracao_ms=")
        assert " modelo=gpt-test " in mensagem
        assert "secreto" not in mensagem and "pessoal" not in mensagem

    def test_mede_tambem_a_chamada_que_falha(self, caplog):
        import logging

        cliente = ClienteOpenAI(cliente=OpenAIFake(ResponsesFake(erro=TimeoutError("lento"))))

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            with pytest.raises(RuntimeError):
                cliente.solicitar_json("s", "u")

        (mensagem,) = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao"]
        assert mensagem.endswith("resultado=erro:TimeoutError")
