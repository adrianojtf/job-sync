"""Testes do adapter que melhora uma responsabilidade ou conquista."""
import pytest

from jobsync.curriculo.adapters.melhorador_de_item_openai_client import MelhoradorDeItemOpenAIClient
from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.refino import PedidoRefino
from jobsync.vaga import AnaliseVaga


class ClienteFake:
    def __init__(self, resposta):
        self.resposta, self.sistema, self.usuario = resposta, None, None

    def solicitar_json(self, prompt_sistema, prompt_usuario):
        self.sistema, self.usuario = prompt_sistema, prompt_usuario
        return self.resposta


def _contexto(**extras) -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga com code review.",
        idioma_alvo="pt",
        analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="x"),
        cargo_alvo="Engenheiro Backend",
        termos_pessoais=("Ana Souza", "ana@ex.com"),
        **extras,
    )


def _melhorar(resposta=None, destino=DestinoDoConteudo.RESPONSABILIDADE, refino=PedidoRefino(), experiencia=None):
    cliente = ClienteFake(resposta if resposta is not None else {"texto_sugerido": "Revisei código."})
    texto = MelhoradorDeItemOpenAIClient(cliente).melhorar(
        destino, "Code reviews de ana@ex.com.", "code reviews", experiencia, _contexto(), refino
    )
    return texto, cliente


def test_devolve_o_texto_sugerido():
    texto, _ = _melhorar()

    assert texto == "Revisei código."


def test_o_prompt_leva_o_que_o_candidato_escreveu_a_vaga_e_o_foco_sem_dados_pessoais():
    _, cliente = _melhorar(refino=PedidoRefino(tentativa=2, sugestoes_anteriores=("Versão antiga.",)))

    assert "Code reviews de" in cliente.usuario
    assert "ana@ex.com" not in cliente.usuario
    assert "Engenheiro Backend" in cliente.usuario
    assert "code reviews" in cliente.usuario
    assert "Foco desta versão: impacto e resultados" in cliente.usuario
    assert "Versão antiga." in cliente.usuario


def test_responsabilidade_pede_uma_frase_com_verbo_de_acao():
    _, cliente = _melhorar()

    assert "responsabilidade" in cliente.usuario.lower()
    assert "verbo de ação" in cliente.sistema


def test_conquista_pede_resultado_sem_inventar_numero():
    _, cliente = _melhorar(destino=DestinoDoConteudo.CONQUISTA)

    assert "conquista" in cliente.usuario.lower()
    assert "não escreva número" in cliente.sistema


def test_o_prompt_inclui_a_experiencia_quando_ha():
    experiencia = ExperienciaAdaptada(
        cargo="Dev", empresa="Acme", periodo="2022", conquistas=(), skills=("Java",)
    )

    _, cliente = _melhorar(experiencia=experiencia)

    assert "Dev - Acme" in cliente.usuario
    assert "Java" in cliente.usuario


@pytest.mark.parametrize("resposta", [{}, {"texto_sugerido": ""}, {"texto_sugerido": 5}, {"outro": "x"}])
def test_resposta_fora_do_formato_levanta_erro(resposta):
    with pytest.raises(ValueError, match="formato"):
        _melhorar(resposta=resposta)
