"""Testes dos adapters OpenAI da elucidação guiada por ATS (JOB-0049)."""
from unittest.mock import Mock

import pytest

from jobsync.curriculo.adapters.gerador_de_perguntas_de_elucidacao_openai_client import (
    GeradorDePerguntasDeElucidacaoOpenAIClient,
)
from jobsync.curriculo.adapters.redator_de_elucidacao_openai_client import RedatorDeElucidacaoOpenAIClient
from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo, TipoDeEvidencia
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import ItemElucidado, PerguntaDeElucidacao, RespostaDoCandidato
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.shared_kernel.adapters.cliente_openai_client import ClienteOpenAI
from jobsync.vaga import AnaliseVaga


def _cliente(resposta: dict) -> Mock:
    cliente = Mock(spec=ClienteOpenAI)
    cliente.solicitar_json.return_value = resposta
    return cliente


def _achado(destino=DestinoDoConteudo.RESPONSABILIDADE, lacuna_real=False) -> AchadoAts:
    return AchadoAts("Kafka", lacuna_real, destino, TipoDeEvidencia.USO, 0)


def _contexto(idioma: str = "pt") -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga de backend com Kafka.",
        idioma_alvo=idioma,
        analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Vaga de backend com Kafka."),
        cargo_alvo="Engenheiro Backend",
        termos_pessoais=("Fulano de Tal", "fulano@example.com"),
    )


def _experiencia() -> ExperienciaAdaptada:
    return ExperienciaAdaptada(
        cargo="Dev",
        empresa="Acme",
        periodo="2022 - Atual",
        conquistas=("Reduzi custos em 20%.",),
        contexto="Fulano de Tal liderou o time de pagamentos.",
        responsabilidades=("Manter APIs.",),
        skills=("Java",),
    )


class TestGeradorDePerguntasDeElucidacaoOpenAIClient:
    def _gerar(self, cliente: Mock, achado=None, experiencia="padrao"):
        experiencia = _experiencia() if experiencia == "padrao" else experiencia
        return GeradorDePerguntasDeElucidacaoOpenAIClient(cliente).gerar(
            achado or _achado(), experiencia, _contexto()
        )

    def test_interpreta_as_perguntas_com_obrigatoriedade(self):
        cliente = _cliente(
            {
                "perguntas": [
                    {"texto": "Como você usou Kafka?", "obrigatoria": True},
                    {"texto": "Houve resultado mensurável?", "obrigatoria": False},
                ]
            }
        )

        perguntas = self._gerar(cliente)

        assert perguntas == (
            PerguntaDeElucidacao("Como você usou Kafka?"),
            PerguntaDeElucidacao("Houve resultado mensurável?", obrigatoria=False),
        )

    def test_obrigatoria_ausente_conta_como_obrigatoria(self):
        perguntas = self._gerar(_cliente({"perguntas": [{"texto": "Como usou Kafka?"}]}))

        assert perguntas[0].obrigatoria is True

    def test_prompt_traz_o_achado_a_experiencia_e_a_vaga(self):
        cliente = _cliente({"perguntas": [{"texto": "Como usou Kafka?"}]})

        self._gerar(cliente, _achado(lacuna_real=True))

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Requisito do ATS: Kafka" in usuario
        assert "RESPONSABILIDADE" in usuario
        assert "lacuna real" in usuario
        assert "Dev - Acme" in usuario
        assert "Vaga de backend com Kafka." in usuario

    def test_anonimiza_o_texto_do_candidato_antes_de_enviar(self):
        cliente = _cliente({"perguntas": [{"texto": "Como usou Kafka?"}]})

        self._gerar(cliente)

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Fulano" not in usuario
        assert "time de pagamentos" in usuario

    def test_sem_experiencia_informa_que_o_item_nao_tem_experiencia(self):
        cliente = _cliente({"perguntas": [{"texto": "Onde usou Kafka?"}]})

        self._gerar(cliente, experiencia=None)

        assert "sem experiência escolhida" in cliente.solicitar_json.call_args.kwargs["prompt_usuario"]

    def test_prompt_de_sistema_pede_pergunta_opcional_de_resultado_so_para_responsabilidade(self):
        cliente = _cliente({"perguntas": [{"texto": "Como usou Kafka?"}]})

        self._gerar(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"].lower()
        assert "obrigatoria" in sistema
        assert "resultado mensurável" in sistema
        assert "português do brasil" in sistema

    @pytest.mark.parametrize(
        "resposta",
        [{}, {"perguntas": "texto"}, {"perguntas": ["texto"]}, {"perguntas": [{"obrigatoria": True}]}, {"perguntas": [{"texto": " "}]}],
    )
    def test_formato_inesperado_levanta_erro(self, resposta):
        with pytest.raises(ValueError, match="perguntas"):
            self._gerar(_cliente(resposta))


class TestRedatorDeElucidacaoOpenAIClient:
    RESPOSTAS = (
        RespostaDoCandidato("Como você usou Kafka?", "Usei Kafka para os eventos de pagamento do Fulano de Tal."),
    )

    def _redigir(self, cliente: Mock, idioma: str = "pt", experiencia="padrao"):
        experiencia = _experiencia() if experiencia == "padrao" else experiencia
        return RedatorDeElucidacaoOpenAIClient(cliente).redigir(
            _achado(), experiencia, self.RESPOSTAS, _contexto(idioma)
        )

    def test_interpreta_o_item_existente_que_a_ia_editou(self):
        cliente = _cliente(
            {
                "itens": [
                    {"destino": "responsabilidade", "texto": "Mantive APIs com Kafka.", "substitui": " Manter APIs. "},
                    {"destino": "responsabilidade", "texto": "Usei Redis.", "substitui": None},
                ]
            }
        )

        assert self._redigir(cliente) == (
            ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Mantive APIs com Kafka.", "Manter APIs."),
            ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Redis."),
        )

    def test_o_prompt_pede_avaliar_a_edicao_de_um_item_existente_antes_de_criar_outro(self):
        cliente = _cliente({"itens": [{"destino": "skill", "texto": "Kafka"}]})

        self._redigir(cliente)

        prompt_sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"]
        assert '"substitui"' in prompt_sistema
        assert "editada" in prompt_sistema

    def test_interpreta_os_itens_com_destino(self):
        cliente = _cliente(
            {
                "itens": [
                    {"destino": "responsabilidade", "texto": "Usei Kafka em eventos de pagamento."},
                    {"destino": "SKILL", "texto": "Kafka"},
                ]
            }
        )

        itens = self._redigir(cliente)

        assert itens == (
            ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka em eventos de pagamento."),
            ItemElucidado(DestinoDoConteudo.SKILL, "Kafka"),
        )

    def test_ignora_item_com_destino_desconhecido_ou_texto_vazio(self):
        cliente = _cliente(
            {
                "itens": [
                    {"destino": "inventado", "texto": "Algo."},
                    {"destino": "skill", "texto": " "},
                    {"destino": "skill", "texto": "Kafka"},
                ]
            }
        )

        assert self._redigir(cliente) == (ItemElucidado(DestinoDoConteudo.SKILL, "Kafka"),)

    @pytest.mark.parametrize(
        "resposta",
        [{}, {"itens": "texto"}, {"itens": []}, {"itens": [{"destino": "inventado", "texto": "x"}]}],
    )
    def test_sem_nenhum_item_valido_levanta_erro(self, resposta):
        with pytest.raises(ValueError, match="itens"):
            self._redigir(_cliente(resposta))

    def test_prompt_traz_as_perguntas_as_respostas_e_o_idioma_anonimizados(self):
        cliente = _cliente({"itens": [{"destino": "skill", "texto": "Kafka"}]})

        self._redigir(cliente, idioma="en")

        usuario = cliente.solicitar_json.call_args.kwargs["prompt_usuario"]
        assert "Pergunta: Como você usou Kafka?" in usuario
        assert "Resposta: Usei Kafka para os eventos de pagamento" in usuario
        assert "Fulano" not in usuario
        assert "inglês" in usuario

    def test_prompt_de_sistema_proibe_inventar_e_define_o_destino_padrao(self):
        cliente = _cliente({"itens": [{"destino": "skill", "texto": "Kafka"}]})

        self._redigir(cliente)

        sistema = cliente.solicitar_json.call_args.kwargs["prompt_sistema"].lower()
        assert "use somente o que o candidato informou" in sistema
        assert "não acrescente fato, número, resultado, tecnologia ou prática" in sistema
        assert "responsabilidade" in sistema
        assert "só use conquista quando" in sistema
