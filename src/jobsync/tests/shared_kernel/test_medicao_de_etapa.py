"""Testes da medição de duração das etapas (diagnóstico de desempenho)."""
import logging

import pytest

from jobsync.shared_kernel.domain.medicao_de_etapa import LOGGER_DE_MEDICAO, medir_etapa


def _mensagens(caplog) -> list[str]:
    return [registro.getMessage() for registro in caplog.records if registro.name == LOGGER_DE_MEDICAO]


class TestMedirEtapa:
    def test_registra_etapa_duracao_e_resultado_ok(self, caplog):
        with caplog.at_level(logging.INFO, logger=LOGGER_DE_MEDICAO):
            with medir_etapa("analisar_vaga"):
                pass

        (mensagem,) = _mensagens(caplog)
        assert mensagem.startswith("etapa=analisar_vaga duracao_ms=")
        assert mensagem.endswith("resultado=ok")

    def test_inclui_campos_extras_em_ordem(self, caplog):
        with caplog.at_level(logging.INFO, logger=LOGGER_DE_MEDICAO):
            with medir_etapa("ajustar_experiencia", indice=2, total=5):
                pass

        (mensagem,) = _mensagens(caplog)
        assert " indice=2 total=5 " in mensagem

    def test_registra_erro_com_o_tipo_da_excecao_e_propaga(self, caplog):
        with caplog.at_level(logging.INFO, logger=LOGGER_DE_MEDICAO):
            with pytest.raises(RuntimeError):
                with medir_etapa("gerar_sugestoes"):
                    raise RuntimeError("detalhe sensível do usuário")

        (mensagem,) = _mensagens(caplog)
        assert mensagem.endswith("resultado=erro:RuntimeError")
        assert "sensível" not in mensagem

    def test_mede_o_tempo_decorrido_em_milissegundos(self, caplog):
        instantes = iter([10.0, 10.25])
        with caplog.at_level(logging.INFO, logger=LOGGER_DE_MEDICAO):
            with medir_etapa("etapa", relogio=lambda: next(instantes)):
                pass

        (mensagem,) = _mensagens(caplog)
        assert "duracao_ms=250 " in mensagem
