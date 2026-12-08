"""Testes para o adaptador GerarSugestoesAtsClient."""

import pytest

from jobsync.ats_score import ResultadoAtsScore
from jobsync.curriculo import Curriculo, SecaoCurriculo, TipoSecao
from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo, TipoDeEvidencia
from jobsync.vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)
from jobsync.curriculo.adapters.gerar_sugestoes_ats_client import GerarSugestoesAtsClient


class ClienteOpenAIFake:
    def __init__(self, resposta):
        self.resposta = resposta
        self.prompt_usuario: str | None = None
        self.prompt_sistema: str | None = None
        self.chamado = False

    def solicitar_json(self, prompt_sistema: str, prompt_usuario: str) -> dict:
        self.chamado = True
        self.prompt_usuario = prompt_usuario
        self.prompt_sistema = prompt_sistema
        return self.resposta


def _curriculo() -> Curriculo:
    return Curriculo(
        nome_completo="Fulano de Tal",
        email="fulano@example.com",
        linkedin="linkedin.com/in/fulano",
        secoes=(SecaoCurriculo(TipoSecao.TECNOLOGIAS, "Tecnologias", "Python, containers com Docker"),),
    )


def _requisito(nome: str) -> RequisitoTecnico:
    return RequisitoTecnico(
        nome=nome,
        categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
        tipo=TipoRequisitoTecnico.EXPLICITO,
        origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
    )


class TestGerarSugestoesAtsClient:
    def test_sem_requisitos_faltantes_nao_chama_a_ia(self):
        cliente_fake = ClienteOpenAIFake({"sugestoes": ["não deveria ser usado"]})
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga qualquer")
        resultado_ats = ResultadoAtsScore(nota=100, requisitos_faltantes=())

        sugestoes = gerador.gerar(_curriculo(), analise, resultado_ats)

        assert cliente_fake.chamado is False
        assert len(sugestoes) == 1
        assert "Nenhuma mudança necessária" in sugestoes[0]

    def test_com_requisitos_faltantes_retorna_um_topico_por_item_da_lista(self):
        cliente_fake = ClienteOpenAIFake(
            {
                "sugestoes": [
                    "Kubernetes: adicione na seção de Tecnologias.",
                    "AWS: lacuna real, não há evidência no currículo.",
                ]
            }
        )
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Vaga que exige Kubernetes e AWS")
        resultado_ats = ResultadoAtsScore(
            nota=50, requisitos_faltantes=(_requisito("Kubernetes"), _requisito("AWS"))
        )

        sugestoes = gerador.gerar(_curriculo(), analise, resultado_ats)

        assert sugestoes == (
            "Kubernetes: adicione na seção de Tecnologias.",
            "AWS: lacuna real, não há evidência no currículo.",
        )
        assert "kubernetes" in cliente_fake.prompt_usuario.lower()
        assert "docker" in cliente_fake.prompt_usuario.lower()

    def test_resposta_vazia_do_modelo_gera_erro(self):
        cliente_fake = ClienteOpenAIFake({"sugestoes": []})
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=50, requisitos_faltantes=(_requisito("Kubernetes"),))

        with pytest.raises(ValueError):
            gerador.gerar(_curriculo(), analise, resultado_ats)

    def test_resposta_como_texto_unico_e_aceita_como_um_topico(self):
        """Tolerância: se o modelo devolver uma string única em vez de lista, vira um tópico só."""
        cliente_fake = ClienteOpenAIFake({"sugestoes": "Adicione Kubernetes na seção de Tecnologias."})
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=50, requisitos_faltantes=(_requisito("Kubernetes"),))

        sugestoes = gerador.gerar(_curriculo(), analise, resultado_ats)

        assert sugestoes == ("Adicione Kubernetes na seção de Tecnologias.",)

    def test_resposta_estruturada_em_dict_nao_quebra(self):
        """Regressão: o modelo às vezes devolve um objeto em vez de lista no campo 'sugestoes'."""
        cliente_fake = ClienteOpenAIFake(
            {"sugestoes": {"Kubernetes": "Considere mencionar experiência com orquestração de containers."}}
        )
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=50, requisitos_faltantes=(_requisito("Kubernetes"),))

        sugestoes = gerador.gerar(_curriculo(), analise, resultado_ats)

        assert any("Kubernetes" in item for item in sugestoes)


class TestAnonimizacaoDasSugestoes:
    def test_o_prompt_enviado_nao_traz_nome_nem_contato_do_candidato(self):
        cliente_fake = ClienteOpenAIFake({"sugestoes": ["Kafka: lacuna real"]})
        curriculo = Curriculo(
            nome_completo="Fulano de Tal",
            email="fulano@example.com",
            linkedin="linkedin.com/in/fulano",
            secoes=(
                SecaoCurriculo(
                    TipoSecao.PERFIL, "Perfil", "Fulano trabalha com Python. Contato: fulano@example.com"
                ),
            ),
        )
        analise = AnaliseVaga(requisitos=(_requisito("Kafka"),), ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=50, requisitos_faltantes=(_requisito("Kafka"),))

        GerarSugestoesAtsClient(cliente_openai=cliente_fake).gerar(curriculo, analise, resultado_ats)

        assert "Fulano" not in cliente_fake.prompt_usuario
        assert "fulano@example.com" not in cliente_fake.prompt_usuario
        assert "Python" in cliente_fake.prompt_usuario


class TestAgrupamentoDeRequisitosRelacionados:
    def test_o_prompt_pede_um_topico_unico_para_requisitos_da_mesma_responsabilidade(self):
        cliente_fake = ClienteOpenAIFake({"ajustes_de_redacao": ["RAG, MCP e agentes de IA: ..."]})
        requisitos = (_requisito("RAG"), _requisito("MCP"), _requisito("Agentes de IA"))
        analise = AnaliseVaga(requisitos=requisitos, ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=40, requisitos_faltantes=requisitos)

        GerarSugestoesAtsClient(cliente_openai=cliente_fake).gerar_separadas(_curriculo(), analise, resultado_ats)

        assert "mesma responsabilidade" in cliente_fake.prompt_sistema
        assert "RAG, MCP e agentes de IA" in cliente_fake.prompt_sistema
        assert "mesma responsabilidade" in cliente_fake.prompt_usuario

    def test_requisitos_agrupados_continuam_com_um_achado_cada(self):
        resposta = {
            "ajustes_de_redacao": ["RAG, MCP e Agentes de IA: explicite o uso na experiência 0."],
            "lacunas": [],
            "achados": [
                {"requisito": nome, "lacuna_real": False, "destino": "responsabilidade", "experiencia": 0}
                for nome in ("RAG", "MCP", "Agentes de IA")
            ],
        }
        requisitos = (_requisito("RAG"), _requisito("MCP"), _requisito("Agentes de IA"))
        analise = AnaliseVaga(requisitos=requisitos, ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=40, requisitos_faltantes=requisitos)

        sugestoes = GerarSugestoesAtsClient(cliente_openai=ClienteOpenAIFake(resposta)).gerar_separadas(
            _curriculo(), analise, resultado_ats, experiencias=("Dev na ACME",)
        )

        assert len(sugestoes.ajustes_de_redacao) == 1
        assert [a.requisito for a in sugestoes.achados] == ["RAG", "MCP", "Agentes de IA"]


class TestSugestoesSeparadas:
    def _gerar(self, resposta):
        cliente_fake = ClienteOpenAIFake(resposta)
        analise = AnaliseVaga(requisitos=(_requisito("Kafka"),), ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=50, requisitos_faltantes=(_requisito("Kafka"),))
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        return gerador.gerar_separadas(_curriculo(), analise, resultado_ats), gerador, analise, resultado_ats

    def test_separa_ajustes_de_redacao_e_lacunas(self):
        sugestoes, *_ = self._gerar({"ajustes_de_redacao": ["Docker: cite na seção Tecnologias"], "lacunas": ["Kafka: sem evidência"]})

        assert sugestoes.ajustes_de_redacao == ("Docker: cite na seção Tecnologias",)
        assert sugestoes.lacunas == ("Kafka: sem evidência",)

    def test_resposta_antiga_com_lista_unica_vira_ajustes_de_redacao(self):
        sugestoes, *_ = self._gerar({"sugestoes": ["Kafka: algo"]})

        assert sugestoes.ajustes_de_redacao == ("Kafka: algo",)
        assert sugestoes.lacunas == ()

    def test_gerar_devolve_as_duas_listas_juntas(self):
        _, gerador, analise, resultado_ats = self._gerar({"ajustes_de_redacao": ["A"], "lacunas": ["B"]})

        assert gerador.gerar(_curriculo(), analise, resultado_ats) == ("A", "B")

    def test_sem_nenhuma_sugestao_falha(self):
        with pytest.raises(ValueError, match="sugestões"):
            self._gerar({"ajustes_de_redacao": [], "lacunas": []})


class TestAchadosDoAts:
    def _gerar(self, resposta, experiencias=("Dev Backend - Acme", "QA - Beta")):
        cliente_fake = ClienteOpenAIFake(resposta)
        analise = AnaliseVaga(requisitos=(_requisito("Kafka"),), ambiguidade=(), texto_original="vaga")
        resultado_ats = ResultadoAtsScore(nota=50, requisitos_faltantes=(_requisito("Kafka"),))
        gerador = GerarSugestoesAtsClient(cliente_openai=cliente_fake)
        sugestoes = gerador.gerar_separadas(_curriculo(), analise, resultado_ats, experiencias)
        return sugestoes, cliente_fake

    def test_interpreta_os_achados_com_destino_evidencia_e_experiencia(self):
        resposta = {
            "ajustes_de_redacao": ["Kafka: cite"],
            "achados": [
                {
                    "requisito": "Kafka",
                    "lacuna_real": False,
                    "destino": "responsabilidade",
                    "tipo_evidencia": "uso",
                    "experiencia": 1,
                }
            ],
        }

        sugestoes, _ = self._gerar(resposta)

        assert sugestoes.achados == (
            AchadoAts("Kafka", False, DestinoDoConteudo.RESPONSABILIDADE, TipoDeEvidencia.USO, 1),
        )

    def test_numera_as_experiencias_no_prompt(self):
        _, cliente_fake = self._gerar({"lacunas": ["Kafka: sem evidência"]})

        assert "0: Dev Backend - Acme" in cliente_fake.prompt_usuario
        assert "1: QA - Beta" in cliente_fake.prompt_usuario

    def test_sem_experiencias_nao_numera_nada_e_o_indice_vira_nulo(self):
        resposta = {
            "lacunas": ["Kafka: sem evidência"],
            "achados": [{"requisito": "Kafka", "lacuna_real": True, "destino": "skill", "experiencia": 0}],
        }

        sugestoes, cliente_fake = self._gerar(resposta, experiencias=())

        assert "Experiências numeradas" not in cliente_fake.prompt_usuario
        assert sugestoes.achados[0].indice_experiencia is None

    def test_descarta_achados_invalidos_sem_perder_as_sugestoes(self):
        resposta = {
            "lacunas": ["Kafka: sem evidência"],
            "achados": [{"requisito": "  "}, "texto solto", {"requisito": "Kafka", "lacuna_real": True}],
        }

        sugestoes, _ = self._gerar(resposta)

        assert sugestoes.lacunas == ("Kafka: sem evidência",)
        assert [a.requisito for a in sugestoes.achados] == ["Kafka"]
        assert sugestoes.achados[0].destino is DestinoDoConteudo.RESPONSABILIDADE

    def test_achados_ausentes_ou_em_formato_inesperado_viram_vazio(self):
        sem_campo, _ = self._gerar({"lacunas": ["Kafka: sem evidência"]})
        formato_errado, _ = self._gerar({"lacunas": ["Kafka: sem evidência"], "achados": "tudo"})

        assert sem_campo.achados == ()
        assert formato_errado.achados == ()

    def test_sem_requisitos_faltantes_nao_ha_achados(self):
        gerador = GerarSugestoesAtsClient(cliente_openai=ClienteOpenAIFake({}))
        analise = AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="vaga")

        sugestoes = gerador.gerar_separadas(
            _curriculo(), analise, ResultadoAtsScore(nota=100, requisitos_faltantes=()), ("Dev - Acme",)
        )

        assert sugestoes.achados == ()
