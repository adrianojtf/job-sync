import pytest

from jobsync.shared_kernel.adapters.cliente_jev_client import RespostasJev, RespostaScoreJev
from jobsync.vaga.adapters.avaliador_descricao_vaga_jev_client import (
    AvaliadorDescricaoVagaJevClient,
)


class ClienteJevFake:
    def __init__(self, respostas, nouls=None, erro=None):
        self.respostas = respostas
        self.nouls = nouls if nouls is not None else {
            "informa_senioridade": 0.9,
            "informa_modalidade": 0.1,
            "informa_tipo_de_contrato": 0.6,
        }
        self.erro = erro
        self.estado = None
        self.perguntas = None
        self.perguntas_noul = None

    def avaliar(self, estado, *, scores=None, escolhas=None, nouls=None):
        self.estado = estado
        self.perguntas = scores
        self.perguntas_noul = nouls
        if self.erro is not None:
            raise self.erro
        return RespostasJev(scores=self.respostas, escolhas={}, nouls=self.nouls)


def _resposta_score(score: float) -> RespostaScoreJev:
    legenda = {
        0: "muito insuficiente",
        1: "insuficiente",
        2: "parcial",
        3: "adequado",
        4: "muito adequado",
    }
    probabilidades = {nivel_ordinal: 0.05 for nivel_ordinal in legenda}
    probabilidades[int(score)] = 0.8
    return RespostaScoreJev(
        pontuacao=score,
        probabilidades=probabilidades,
        confianca=0.85,
        legenda=legenda,
    )


class TestAvaliadorDescricaoVagaJevClient:
    def test_avalia_quatro_dimensoes_e_mapeia_resultado_de_dominio(self):
        respostas = {
            "completude": _resposta_score(3),
            "clareza": _resposta_score(4),
            "relevancia": _resposta_score(2),
            "inclusao": _resposta_score(3),
            "exigencias_proporcionais": _resposta_score(3),
            "descricao_especifica": _resposta_score(3),
        }
        cliente_jev = ClienteJevFake(respostas)
        avaliador = AvaliadorDescricaoVagaJevClient(cliente_jev=cliente_jev)
        descricao = "Pessoa desenvolvedora Python com experiência em APIs."

        avaliacao = avaliador.avaliar(descricao)

        assert cliente_jev.estado == descricao
        assert set(cliente_jev.perguntas) == {
            "completude",
            "clareza",
            "relevancia",
            "inclusao",
            "exigencias_proporcionais",
            "descricao_especifica",
        }
        assert all(len(pergunta.criterios) == 5 for pergunta in cliente_jev.perguntas.values())
        assert avaliacao.completude.score == 75
        assert avaliacao.clareza.score == 100
        assert avaliacao.relevancia.score == 50
        assert avaliacao.inclusao.score == 75
        assert avaliacao.score == 75

    def test_rubrica_de_inclusao_premia_linguagem_neutra(self):
        cliente_jev = ClienteJevFake(
            {
                "completude": _resposta_score(2),
                "clareza": _resposta_score(2),
                "relevancia": _resposta_score(2),
                "inclusao": _resposta_score(4),
                "exigencias_proporcionais": _resposta_score(2),
                "descricao_especifica": _resposta_score(2),
            }
        )
        avaliador = AvaliadorDescricaoVagaJevClient(cliente_jev=cliente_jev)

        avaliador.avaliar("Descrição da vaga.")

        criterios = cliente_jev.perguntas["inclusao"].criterios
        assert "Muito excludente" in criterios[0]
        assert "Muito inclusiva" in criterios[4]

    def test_avalia_os_sinais_de_alerta_com_rubricas_positivas(self):
        respostas = {nome: _resposta_score(2) for nome in (
            "completude", "clareza", "relevancia", "inclusao", "exigencias_proporcionais", "descricao_especifica"
        )}
        respostas["exigencias_proporcionais"] = _resposta_score(0)
        respostas["descricao_especifica"] = _resposta_score(4)
        cliente_jev = ClienteJevFake(respostas)
        avaliador = AvaliadorDescricaoVagaJevClient(cliente_jev=cliente_jev)

        avaliacao = avaliador.avaliar("Descrição da vaga.")

        assert avaliacao.exigencias_proporcionais.score == 0
        assert avaliacao.descricao_especifica.score == 100
        criterios = cliente_jev.perguntas["exigencias_proporcionais"].criterios
        assert "Desproporcionais" in criterios[0]
        assert "Proporcionais" in criterios[4]

    def test_pergunta_se_o_anuncio_informa_senioridade_modalidade_e_contrato(self):
        respostas = {nome: _resposta_score(2) for nome in (
            "completude", "clareza", "relevancia", "inclusao", "exigencias_proporcionais", "descricao_especifica"
        )}
        cliente_jev = ClienteJevFake(respostas)
        avaliador = AvaliadorDescricaoVagaJevClient(cliente_jev=cliente_jev)

        avaliacao = avaliador.avaliar("Descrição da vaga.")

        assert set(cliente_jev.perguntas_noul) == {
            "informa_senioridade",
            "informa_modalidade",
            "informa_tipo_de_contrato",
        }
        assert "senioridade" in cliente_jev.perguntas_noul["informa_senioridade"].instrucoes
        assert avaliacao.informacoes.senioridade.informada is True
        assert avaliacao.informacoes.senioridade.certeza == 0.9
        assert avaliacao.informacoes.modalidade.informada is False
        assert avaliacao.informacoes.tipo_de_contrato.informada is True

    def test_salario_e_beneficios_ficam_fora_da_analise(self):
        respostas = {nome: _resposta_score(2) for nome in (
            "completude", "clareza", "relevancia", "inclusao", "exigencias_proporcionais", "descricao_especifica"
        )}
        cliente_jev = ClienteJevFake(respostas)

        AvaliadorDescricaoVagaJevClient(cliente_jev=cliente_jev).avaliar("Descrição.")

        perguntas = " ".join(p.instrucoes for p in cliente_jev.perguntas_noul.values())
        assert "salário" not in perguntas.lower() and "benefício" not in perguntas.lower()

    def test_score_geral_pondera_as_dimensoes(self):
        respostas = {
            "completude": _resposta_score(4),
            "clareza": _resposta_score(0),
            "relevancia": _resposta_score(0),
            "inclusao": _resposta_score(0),
            "exigencias_proporcionais": _resposta_score(4),
            "descricao_especifica": _resposta_score(4),
        }
        avaliador = AvaliadorDescricaoVagaJevClient(cliente_jev=ClienteJevFake(respostas))

        avaliacao = avaliador.avaliar("Descrição.")

        assert avaliacao.score == 40

    @pytest.mark.parametrize("erro", [RuntimeError("falha"), ValueError("resposta inválida")])
    def test_propaga_a_falha_do_jev(self, erro):
        avaliador = AvaliadorDescricaoVagaJevClient(cliente_jev=ClienteJevFake({}, erro=erro))

        with pytest.raises(type(erro)):
            avaliador.avaliar("Descrição.")
