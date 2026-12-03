import os
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from jobsync.shared_kernel.adapters.cliente_jev_client import (
    MODELO_PADRAO,
    ClienteJev,
    PerguntaEscolha,
    PerguntaNoul,
    PerguntaScore,
)


class ScoreFake:
    def __init__(self, instructions: str, criteria: list[str]):
        self.instructions = instructions
        self.criteria = criteria


class EscolhaFake:
    def __init__(self, instructions: str, criteria: dict[str, str]):
        self.instructions = instructions
        self.criteria = criteria


class NoulFake:
    def __init__(self, instructions: str, criteria=None):
        self.instructions = instructions
        self.criteria = criteria


class CriteriosNoulFake:
    def __init__(self, true: str, false: str):
        self.true = true
        self.false = false


class TypeSafeClientCompletoFake:
    def __init__(self, scores=None, choices=None, nouls=None, erro: Exception | None = None):
        self._resposta = SimpleNamespace(scores=scores or {}, choices=choices or {}, nouls=nouls or {})
        self._erro = erro
        self.chamadas = []

    def system_one(self, state, questions):
        self.chamadas.append((state, questions))
        if self._erro is not None:
            raise self._erro
        return self._resposta


def _cliente_completo(sdk_client):
    return ClienteJev(
        cliente=sdk_client,
        fabrica_score=ScoreFake,
        fabrica_escolha=EscolhaFake,
        fabrica_noul=NoulFake,
        fabrica_criterios_noul=CriteriosNoulFake,
    )


def _pergunta_idioma():
    return PerguntaEscolha(
        instrucoes="Em que idioma está o texto?",
        criterios={"pt": "Português", "en": "Inglês", "outro": "Qualquer outro idioma"},
    )


class TypeSafeClientFake:
    def __init__(self, scores=None, erro: Exception | None = None):
        self._scores = scores or {}
        self._erro = erro
        self.estado = None
        self.perguntas = None

    def system_one(self, state, questions):
        self.estado = state
        self.perguntas = questions
        if self._erro is not None:
            raise self._erro
        return SimpleNamespace(scores=self._scores)


def _resposta_score():
    return SimpleNamespace(
        score=2.5,
        probabilities={0: 0.1, 1: 0.2, 2: 0.3, 3: 0.3, 4: 0.1},
        confidence=0.75,
        legend={
            0: "muito insuficiente",
            1: "insuficiente",
            2: "parcial",
            3: "adequado",
            4: "muito bom",
        },
    )


class TestClienteJev:
    def test_envia_perguntas_score_e_normaliza_respostas(self):
        resposta_score = _resposta_score()
        sdk_client = TypeSafeClientFake(
            scores={"clareza": resposta_score, "relevancia": resposta_score}
        )
        cliente = ClienteJev(cliente=sdk_client, fabrica_score=ScoreFake)
        perguntas = {
            "clareza": PerguntaScore(
                instrucoes="Avalie a clareza.",
                criterios=("muito baixo", "baixo", "medio", "alto", "muito alto"),
            ),
            "relevancia": PerguntaScore(
                instrucoes="Avalie a relevancia.",
                criterios=("muito baixa", "baixa", "media", "alta", "muito alta"),
            ),
        }

        respostas = cliente.avaliar_scores(
            estado={"descricao": "Texto a avaliar."},
            perguntas=perguntas,
        )

        assert sdk_client.estado == {"descricao": "Texto a avaliar."}
        assert sdk_client.perguntas["clareza"].instructions == "Avalie a clareza."
        assert sdk_client.perguntas["clareza"].criteria == [
            "muito baixo",
            "baixo",
            "medio",
            "alto",
            "muito alto",
        ]
        assert respostas["clareza"].normalizar().score == 62
        assert respostas["clareza"].normalizar().nivel == "parcial"
        assert respostas["clareza"].normalizar().confianca == 0.75

    def test_nao_chama_o_sdk_sem_perguntas(self):
        sdk_client = TypeSafeClientFake()
        cliente = ClienteJev(cliente=sdk_client, fabrica_score=ScoreFake)

        with pytest.raises(ValueError, match="pelo menos uma pergunta"):
            cliente.avaliar_scores("estado", {})

        assert sdk_client.estado is None

    @pytest.mark.parametrize(
        "erro",
        [
            TimeoutError("timeout com detalhe"),
            PermissionError("credencial inválida"),
        ],
    )
    def test_traduz_falha_do_sdk_sem_expor_detalhes(self, erro):
        sdk_client = TypeSafeClientFake(erro=erro)
        cliente = ClienteJev(cliente=sdk_client, fabrica_score=ScoreFake)
        perguntas = {
            "clareza": PerguntaScore(
                instrucoes="Avalie a clareza.",
                criterios=("muito baixo", "baixo", "medio", "alto", "muito alto"),
            )
        }

        with pytest.raises(RuntimeError, match="Falha ao consultar o Jev") as erro:
            cliente.avaliar_scores("estado", perguntas)

        assert "timeout com detalhe" not in str(erro.value)
        assert "credencial inválida" not in str(erro.value)

    def test_resposta_sem_score_solicitado_e_rejeitada(self):
        cliente = ClienteJev(cliente=TypeSafeClientFake(), fabrica_score=ScoreFake)
        perguntas = {
            "clareza": PerguntaScore(
                instrucoes="Avalie a clareza.",
                criterios=("muito baixo", "baixo", "medio", "alto", "muito alto"),
            )
        }

        with pytest.raises(ValueError, match="Resposta de score inválida"):
            cliente.avaliar_scores("estado", perguntas)

    def test_resposta_com_campos_ausentes_e_rejeitada(self):
        resposta_sem_confianca = SimpleNamespace(score=2.0)
        sdk_client = TypeSafeClientFake(scores={"clareza": resposta_sem_confianca})
        cliente = ClienteJev(cliente=sdk_client, fabrica_score=ScoreFake)
        perguntas = {
            "clareza": PerguntaScore(
                instrucoes="Avalie a clareza.",
                criterios=("muito baixo", "baixo", "medio", "alto", "muito alto"),
            )
        }

        with pytest.raises(ValueError, match="Resposta de score inválida"):
            cliente.avaliar_scores("estado", perguntas)

    def test_configura_sdk_com_chave_e_modelo_do_ambiente(self):
        clientes = []

        class TypeSafeSDKFake:
            def __init__(self, api_key: str, model: str):
                clientes.append((api_key, model))

        sdk = SimpleNamespace(Score=ScoreFake, TypeSafeClient=TypeSafeSDKFake)
        with patch.dict(
            os.environ,
            {"TYPESAFE_API_KEY": "test-key", "TYPESAFE_MODEL": "jev-test"},
        ):
            with patch.dict(sys.modules, {"typesafe_sdk": sdk}):
                ClienteJev()

        assert clientes == [("test-key", "jev-test")]

    def test_modelo_padrao_e_jev_1_14(self):
        clientes = []

        class TypeSafeSDKFake:
            def __init__(self, api_key: str, model: str):
                clientes.append((api_key, model))

        sdk = SimpleNamespace(Score=ScoreFake, TypeSafeClient=TypeSafeSDKFake)
        with patch.dict(os.environ):
            os.environ.pop("TYPESAFE_MODEL", None)
            os.environ["TYPESAFE_API_KEY"] = "test-key"
            with patch.dict(sys.modules, {"typesafe_sdk": sdk}):
                ClienteJev()

        assert clientes == [("test-key", MODELO_PADRAO)]

    def test_chave_api_e_obrigatoria_sem_cliente_injetado(self):
        with patch.dict(os.environ):
            os.environ.pop("TYPESAFE_API_KEY", None)

            with pytest.raises(ValueError, match="TYPESAFE_API_KEY"):
                ClienteJev()

    def test_pergunta_score_rejeita_rubrica_invalida(self):
        with pytest.raises(ValueError, match="exatamente cinco níveis"):
            PerguntaScore(instrucoes="Avalie", criterios=("alto",))

    def test_envia_pergunta_de_escolha_e_mapeia_a_resposta(self):
        resposta = SimpleNamespace(
            choice="en",
            probabilities={"pt": 0.05, "en": 0.9, "outro": 0.05},
            confidence=0.9,
        )
        sdk_client = TypeSafeClientCompletoFake(choices={"idioma": resposta})
        cliente = _cliente_completo(sdk_client)

        respostas = cliente.avaliar_escolhas("Texto em inglês.", {"idioma": _pergunta_idioma()})

        estado, perguntas = sdk_client.chamadas[0]
        assert estado == "Texto em inglês."
        assert perguntas["idioma"].instructions == "Em que idioma está o texto?"
        assert perguntas["idioma"].criteria == {"pt": "Português", "en": "Inglês", "outro": "Qualquer outro idioma"}
        assert respostas["idioma"].escolha == "en"
        assert respostas["idioma"].confianca == 0.9
        assert respostas["idioma"].probabilidades["en"] == 0.9

    def test_rejeita_escolha_fora_das_opcoes_da_pergunta(self):
        resposta = SimpleNamespace(choice="fr", probabilities={"fr": 1.0}, confidence=0.9)
        cliente = _cliente_completo(TypeSafeClientCompletoFake(choices={"idioma": resposta}))

        with pytest.raises(ValueError, match="Resposta de escolha inválida"):
            cliente.avaliar_escolhas("texto", {"idioma": _pergunta_idioma()})

    def test_rejeita_confianca_fora_do_intervalo_na_escolha(self):
        resposta = SimpleNamespace(choice="pt", probabilities={"pt": 1.0}, confidence=1.7)
        cliente = _cliente_completo(TypeSafeClientCompletoFake(choices={"idioma": resposta}))

        with pytest.raises(ValueError, match="Resposta de escolha inválida"):
            cliente.avaliar_escolhas("texto", {"idioma": _pergunta_idioma()})

    def test_envia_pergunta_noul_com_criterios_e_devolve_a_probabilidade(self):
        sdk_client = TypeSafeClientCompletoFake(nouls={"informa_modalidade": SimpleNamespace(noul=0.92)})
        cliente = _cliente_completo(sdk_client)
        pergunta = PerguntaNoul(
            instrucoes="O anúncio informa a modalidade de trabalho?",
            criterio_verdadeiro="Cita remoto, híbrido ou presencial.",
            criterio_falso="Não cita a modalidade.",
        )

        respostas = cliente.avaliar_nouls("anúncio", {"informa_modalidade": pergunta})

        _, perguntas = sdk_client.chamadas[0]
        assert perguntas["informa_modalidade"].instructions == "O anúncio informa a modalidade de trabalho?"
        assert perguntas["informa_modalidade"].criteria.true == "Cita remoto, híbrido ou presencial."
        assert perguntas["informa_modalidade"].criteria.false == "Não cita a modalidade."
        assert respostas["informa_modalidade"] == 0.92

    def test_pergunta_noul_sem_criterios_nao_envia_criterios(self):
        sdk_client = TypeSafeClientCompletoFake(nouls={"x": SimpleNamespace(noul=0.1)})
        cliente = _cliente_completo(sdk_client)

        cliente.avaliar_nouls("texto", {"x": PerguntaNoul(instrucoes="A afirmação é verdadeira?")})

        assert sdk_client.chamadas[0][1]["x"].criteria is None

    @pytest.mark.parametrize("valor", [-0.1, 1.2, float("nan")])
    def test_rejeita_noul_fora_do_intervalo(self, valor):
        sdk_client = TypeSafeClientCompletoFake(nouls={"x": SimpleNamespace(noul=valor)})
        cliente = _cliente_completo(sdk_client)

        with pytest.raises(ValueError, match="Resposta Noul inválida"):
            cliente.avaliar_nouls("texto", {"x": PerguntaNoul(instrucoes="Pergunta?")})

    def test_avalia_score_escolha_e_noul_em_uma_unica_requisicao(self):
        sdk_client = TypeSafeClientCompletoFake(
            scores={"clareza": _resposta_score()},
            choices={"idioma": SimpleNamespace(choice="pt", probabilities={"pt": 0.9}, confidence=0.9)},
            nouls={"informa": SimpleNamespace(noul=0.8)},
        )
        cliente = _cliente_completo(sdk_client)

        respostas = cliente.avaliar(
            "texto",
            scores={"clareza": PerguntaScore("Avalie.", ("a", "b", "c", "d", "e"))},
            escolhas={"idioma": _pergunta_idioma()},
            nouls={"informa": PerguntaNoul(instrucoes="Informa?")},
        )

        assert len(sdk_client.chamadas) == 1
        assert set(sdk_client.chamadas[0][1]) == {"clareza", "idioma", "informa"}
        assert respostas.scores["clareza"].normalizar().score == 62
        assert respostas.escolhas["idioma"].escolha == "pt"
        assert respostas.nouls["informa"] == 0.8

    def test_rejeita_nome_de_pergunta_repetido_entre_tipos(self):
        sdk_client = TypeSafeClientCompletoFake()
        cliente = _cliente_completo(sdk_client)

        with pytest.raises(ValueError, match="nome de pergunta repetido"):
            cliente.avaliar(
                "texto",
                escolhas={"x": _pergunta_idioma()},
                nouls={"x": PerguntaNoul(instrucoes="Pergunta?")},
            )

        assert sdk_client.chamadas == []

    def test_nao_chama_o_sdk_sem_nenhuma_pergunta(self):
        sdk_client = TypeSafeClientCompletoFake()
        cliente = _cliente_completo(sdk_client)

        with pytest.raises(ValueError, match="pelo menos uma pergunta"):
            cliente.avaliar("texto")

        assert sdk_client.chamadas == []

    def test_traduz_falha_do_sdk_nas_escolhas_sem_expor_detalhes(self):
        sdk_client = TypeSafeClientCompletoFake(erro=TimeoutError("timeout com detalhe"))
        cliente = _cliente_completo(sdk_client)

        with pytest.raises(RuntimeError, match="Falha ao consultar o Jev") as erro:
            cliente.avaliar_escolhas("texto", {"idioma": _pergunta_idioma()})

        assert "timeout com detalhe" not in str(erro.value)

    def test_resposta_sem_a_escolha_solicitada_e_rejeitada(self):
        cliente = _cliente_completo(TypeSafeClientCompletoFake())

        with pytest.raises(ValueError, match="Resposta de escolha inválida"):
            cliente.avaliar_escolhas("texto", {"idioma": _pergunta_idioma()})

    def test_carrega_as_fabricas_de_escolha_e_noul_do_sdk_so_quando_usadas(self):
        sdk_client = TypeSafeClientCompletoFake(nouls={"x": SimpleNamespace(noul=0.5)})
        sdk = SimpleNamespace(Noul=NoulFake, NoulCriteria=CriteriosNoulFake)
        cliente = ClienteJev(cliente=sdk_client)

        with patch.dict(sys.modules, {"typesafe_sdk": sdk}):
            respostas = cliente.avaliar_nouls("texto", {"x": PerguntaNoul(instrucoes="Pergunta?")})

        assert respostas["x"] == 0.5


class TestPerguntaEscolha:
    def test_rejeita_instrucoes_vazias(self):
        with pytest.raises(ValueError, match="instruções"):
            PerguntaEscolha(instrucoes=" ", criterios={"a": "A", "b": "B"})

    def test_exige_pelo_menos_duas_opcoes(self):
        with pytest.raises(ValueError, match="entre 2 e 255"):
            PerguntaEscolha(instrucoes="Escolha", criterios={"a": "A"})

    def test_rejeita_mais_de_255_opcoes(self):
        criterios = {str(i): f"Opção {i}" for i in range(256)}

        with pytest.raises(ValueError, match="entre 2 e 255"):
            PerguntaEscolha(instrucoes="Escolha", criterios=criterios)

    def test_rejeita_descricao_de_opcao_vazia(self):
        with pytest.raises(ValueError, match="descrição"):
            PerguntaEscolha(instrucoes="Escolha", criterios={"a": "A", "b": " "})


class TestPerguntaNoul:
    def test_rejeita_instrucoes_vazias(self):
        with pytest.raises(ValueError, match="instruções"):
            PerguntaNoul(instrucoes="")

    def test_criterios_sao_opcionais(self):
        pergunta = PerguntaNoul(instrucoes="A afirmação é verdadeira?")

        assert pergunta.criterio_verdadeiro is None
        assert pergunta.criterio_falso is None

    def test_exige_os_dois_criterios_quando_um_deles_e_informado(self):
        with pytest.raises(ValueError, match="os dois critérios"):
            PerguntaNoul(instrucoes="Pergunta?", criterio_verdadeiro="Sim")


class TestClienteJevMedicao:
    def test_mede_a_chamada_com_o_modelo_e_o_tipo_de_erro(self, caplog):
        import logging

        sdk_client = TypeSafeClientCompletoFake(erro=TimeoutError("lento"))
        cliente = _cliente_completo(sdk_client)

        with caplog.at_level(logging.INFO, logger="jobsync.medicao"):
            with pytest.raises(RuntimeError):
                cliente.avaliar("estado pessoal", nouls={"n": PerguntaNoul(instrucoes="ok?")})

        (mensagem,) = [r.getMessage() for r in caplog.records if r.name == "jobsync.medicao"]
        assert mensagem.startswith("etapa=chamada_jev duracao_ms=")
        assert "modelo=" in mensagem
        assert mensagem.endswith("resultado=erro:TimeoutError")
        assert "pessoal" not in mensagem
