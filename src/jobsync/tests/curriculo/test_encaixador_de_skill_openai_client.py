"""Testes do adapter EncaixadorDeSkillOpenAIClient (JOB-0050)."""
from unittest.mock import Mock

import pytest

from jobsync.curriculo.adapters.encaixador_de_skill_openai_client import EncaixadorDeSkillOpenAIClient
from jobsync.curriculo.domain.adicao_de_skill import ExperienciaParaEncaixe, PropostaDeEncaixe
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.vaga import AnaliseVaga

EXPERIENCIAS = (
    ExperienciaParaEncaixe(0, "Dev", "Acme", ("Mantive APIs de pagamento.", "Fulano de Tal revisou código.")),
    ExperienciaParaEncaixe(2, "QA", "Beta", ("Automatizei testes.",)),
)


def _cliente(resposta: dict) -> Mock:
    cliente = Mock(spec=ClienteOpenAI)
    cliente.solicitar_json.return_value = resposta
    return cliente


def _contexto() -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga com Redis.",
        idioma_alvo="pt",
        analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Vaga com Redis."),
        termos_pessoais=("Fulano de Tal", "fulano@example.com"),
    )


def _propor(cliente: Mock):
    return EncaixadorDeSkillOpenAIClient(cliente).propor("Redis", EXPERIENCIAS, _contexto())


class TestEncaixadorDeSkillOpenAIClient:
    def test_interpreta_as_propostas_com_o_original_do_dado(self):
        cliente = _cliente(
            {"propostas": [{"experiencia": 2, "responsabilidade": 0, "reescrita": "Automatizei testes com Redis."}]}
        )

        propostas = _propor(cliente)

        assert propostas == (PropostaDeEncaixe(2, 0, "Automatizei testes.", "Automatizei testes com Redis."),)

    def test_sem_encaixe_a_ia_devolve_null_e_a_proposta_some(self):
        cliente = _cliente(
            {"propostas": [{"experiencia": 0, "responsabilidade": None, "reescrita": None}]}
        )

        assert _propor(cliente) == ()

    def test_lista_vazia_e_resposta_valida(self):
        assert _propor(_cliente({"propostas": []})) == ()

    def test_ignora_proposta_com_indice_que_nao_foi_enviado(self):
        cliente = _cliente(
            {
                "propostas": [
                    {"experiencia": 1, "responsabilidade": 0, "reescrita": "x com Redis."},
                    {"experiencia": 0, "responsabilidade": 7, "reescrita": "x com Redis."},
                ]
            }
        )

        assert _propor(cliente) == ()

    @pytest.mark.parametrize("resposta", [{}, {"propostas": "texto"}, {"propostas": ["texto"]}])
    def test_formato_inesperado_levanta_erro(self, resposta):
        with pytest.raises(ValueError, match="propostas"):
            _propor(_cliente(resposta))

    def test_prompt_numera_experiencias_e_responsabilidades_e_anonimiza(self):
        cliente = _cliente({"propostas": []})

        _propor(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Skill a incluir: Redis" in usuario
        assert "Experiência 2: QA - Beta" in usuario
        assert "[0] Mantive APIs de pagamento." in usuario
        assert "Fulano" not in usuario
        assert "revisou código" in usuario

    def test_prompt_de_sistema_so_permite_acrescentar_a_tecnologia(self):
        cliente = _cliente({"propostas": []})

        _propor(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"].lower()
        assert "no máximo uma responsabilidade por experiência" in sistema
        assert "mantenha todas as palavras do original" in sistema
        assert "não acrescente número" in sistema
        assert "null" in sistema
