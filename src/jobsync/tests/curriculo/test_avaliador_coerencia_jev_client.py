import json

import pytest

from jobsync.curriculo.adapters.avaliador_coerencia_jev_client import (
    RUBRICAS_DE_COERENCIA,
    AvaliadorCoerenciaJevClient,
)
from jobsync.curriculo.domain.avaliacao_coerencia import (
    DimensaoCoerencia,
    SecaoParaAvaliacao,
    TipoSecaoAvaliada,
)
from jobsync.curriculo.domain.avaliador_coerencia_port import AvaliadorCoerenciaPort
from jobsync.shared_kernel.adapters.cliente_jev_client import RespostaScoreJev


class ClienteJevFake:
    def __init__(self, score: float = 3, erro: Exception | None = None):
        self.score = score
        self.erro = erro
        self.chamadas = []

    def avaliar_scores(self, estado, perguntas):
        if self.erro is not None:
            raise self.erro
        self.chamadas.append((estado, perguntas))
        return {nome: _resposta_score(self.score) for nome in perguntas}

    @property
    def estado(self):
        return self.chamadas[-1][0]

    @property
    def perguntas(self):
        return self.chamadas[-1][1]


def _resposta_score(score: float) -> RespostaScoreJev:
    legenda = {
        0: "muito insuficiente",
        1: "insuficiente",
        2: "parcial",
        3: "adequado",
        4: "muito adequado",
    }
    probabilidades = {nivel: 0.05 for nivel in legenda}
    probabilidades[int(score)] = 0.8
    return RespostaScoreJev(
        pontuacao=score, probabilidades=probabilidades, confianca=0.85, legenda=legenda
    )


def _secao(tipo: TipoSecaoAvaliada, texto: str = "Texto adaptado da seção.") -> SecaoParaAvaliacao:
    return SecaoParaAvaliacao(tipo=tipo, rotulo="Experiência: Dev na Acme", texto=texto)


class TestAvaliadorCoerenciaJevClient:
    def test_e_uma_implementacao_da_porta(self):
        assert isinstance(AvaliadorCoerenciaJevClient(cliente_jev=ClienteJevFake()), AvaliadorCoerenciaPort)

    @pytest.mark.parametrize("tipo", list(TipoSecaoAvaliada))
    def test_pergunta_so_as_dimensoes_da_matriz_do_tipo_da_secao(self, tipo):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)
        secao = _secao(tipo)

        avaliador.avaliar(secao, "Base do perfil.", "Vaga de backend.")

        assert set(cliente_jev.perguntas) == {dimensao.value for dimensao in secao.dimensoes}

    def test_experiencia_envia_texto_base_e_vaga_sem_o_rotulo(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliador.avaliar(
            _secao(TipoSecaoAvaliada.EXPERIENCIA, "Texto da experiência."),
            "Base da experiência.",
            "Vaga de backend com Python.",
        )

        assert cliente_jev.estado == {
            "secao": {"tipo": "experiencia", "texto": "Texto da experiência."},
            "base_do_perfil": "Base da experiência.",
            "descricao_vaga": "Vaga de backend com Python.",
        }

    def test_traduz_cada_resposta_para_o_resultado_da_dimensao(self):
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=ClienteJevFake(score=3))

        avaliacao = avaliador.avaliar(_secao(TipoSecaoAvaliada.EXPERIENCIA), "Base.", "Vaga.")

        assert avaliacao.tipo is TipoSecaoAvaliada.EXPERIENCIA
        assert avaliacao.rotulo == "Experiência: Dev na Acme"
        assert set(avaliacao.dimensoes) == {
            DimensaoCoerencia.FIDELIDADE_PERFIL,
            DimensaoCoerencia.PLAUSIBILIDADE_CONQUISTAS,
            DimensaoCoerencia.ADERENCIA_VAGA,
        }
        assert avaliacao.dimensoes[DimensaoCoerencia.FIDELIDADE_PERFIL].score == 75
        assert avaliacao.dimensoes[DimensaoCoerencia.FIDELIDADE_PERFIL].confianca == 0.85
        assert avaliacao.score == 75
        assert avaliacao.sem_correspondencia_no_perfil is False

    def test_score_baixo_vira_secao_sinalizada(self):
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=ClienteJevFake(score=0))

        avaliacao = avaliador.avaliar(_secao(TipoSecaoAvaliada.RESUMO), "Base.", "Vaga.")

        assert avaliacao.score == 0
        assert avaliacao.sinalizada is True

    def test_rascunho_inteiro_nao_envia_base_nem_avalia_fidelidade(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliacao = avaliador.avaliar(
            _secao(TipoSecaoAvaliada.RASCUNHO_INTEIRO), "Base que deve ser ignorada.", "Vaga."
        )

        assert "base_do_perfil" not in cliente_jev.estado
        assert set(avaliacao.dimensoes) == {
            DimensaoCoerencia.COERENCIA_INTERNA,
            DimensaoCoerencia.CONSISTENCIA_IDIOMA,
        }

    def test_experiencia_sem_base_nao_pergunta_a_fidelidade_e_fica_sinalizada(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliacao = avaliador.avaliar(_secao(TipoSecaoAvaliada.EXPERIENCIA), "", "Vaga.")

        assert set(cliente_jev.perguntas) == {"plausibilidade_conquistas", "aderencia_vaga"}
        assert "base_do_perfil" not in cliente_jev.estado
        assert avaliacao.sem_correspondencia_no_perfil is True
        assert avaliacao.sinalizada is True
        assert DimensaoCoerencia.FIDELIDADE_PERFIL not in avaliacao.dimensoes

    def test_experiencia_com_base_em_branco_conta_como_sem_base(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliacao = avaliador.avaliar(_secao(TipoSecaoAvaliada.EXPERIENCIA), "  \n", "Vaga.")

        assert avaliacao.sem_correspondencia_no_perfil is True

    @pytest.mark.parametrize("tipo", [TipoSecaoAvaliada.RESUMO, TipoSecaoAvaliada.COMPETENCIAS])
    def test_resumo_e_competencias_exigem_base(self, tipo):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        with pytest.raises(ValueError, match="base"):
            avaliador.avaliar(_secao(tipo), "", "Vaga.")

        assert cliente_jev.chamadas == []

    def test_anonimiza_o_texto_e_a_base_antes_de_enviar(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliador.avaliar(
            _secao(
                TipoSecaoAvaliada.EXPERIENCIA,
                "Maria Silva liderou o time. Contato: maria@exemplo.com.",
            ),
            "Perfil de Maria Silva em https://www.linkedin.com/in/maria-silva e (11) 98888-7777.",
            "Vaga de backend.",
            termos_pessoais=("Maria Silva", "maria@exemplo.com"),
        )

        enviado = json.dumps(cliente_jev.estado, ensure_ascii=False)
        assert "Maria" not in enviado
        assert "Silva" not in enviado
        assert "maria@exemplo.com" not in enviado
        assert "linkedin.com" not in enviado
        assert "98888" not in enviado
        assert "liderou o time" in enviado

    def test_anonimiza_contatos_mesmo_sem_termos_pessoais(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliador.avaliar(
            _secao(TipoSecaoAvaliada.RESUMO, "Fale comigo: pessoa@exemplo.com"),
            "Base.",
            "Vaga.",
        )

        assert "pessoa@exemplo.com" not in json.dumps(cliente_jev.estado)

    def test_nao_altera_numeros_e_periodos_do_curriculo(self):
        cliente_jev = ClienteJevFake()
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=cliente_jev)

        avaliador.avaliar(
            _secao(TipoSecaoAvaliada.EXPERIENCIA, "Reduzi custos em 35% entre 2020 - 2022."),
            "Base.",
            "Vaga.",
            termos_pessoais=("Maria Silva",),
        )

        assert cliente_jev.estado["secao"]["texto"] == "Reduzi custos em 35% entre 2020 - 2022."

    @pytest.mark.parametrize("erro", [RuntimeError("Falha ao consultar o Jev."), ValueError("Resposta inválida.")])
    def test_erros_do_provedor_sobem_sem_traducao(self, erro):
        avaliador = AvaliadorCoerenciaJevClient(cliente_jev=ClienteJevFake(erro=erro))

        with pytest.raises(type(erro)):
            avaliador.avaliar(_secao(TipoSecaoAvaliada.RESUMO), "Base.", "Vaga.")


class TestRubricasDeCoerencia:
    def test_ha_uma_rubrica_para_cada_dimensao(self):
        assert set(RUBRICAS_DE_COERENCIA) == {dimensao.value for dimensao in DimensaoCoerencia}

    def test_cada_rubrica_tem_cinco_niveis(self):
        assert all(len(pergunta.criterios) == 5 for pergunta in RUBRICAS_DE_COERENCIA.values())

    def test_a_fidelidade_diz_que_a_base_e_o_unico_fato_aceito(self):
        instrucoes = RUBRICAS_DE_COERENCIA["fidelidade_perfil"].instrucoes.lower()

        assert "único fato aceito" in instrucoes

    def test_a_fidelidade_separa_reformulacao_de_afirmacao_nova(self):
        instrucoes = RUBRICAS_DE_COERENCIA["fidelidade_perfil"].instrucoes.lower()

        assert "reformular" in instrucoes
        assert "afirmação nova" in instrucoes

    @pytest.mark.parametrize(
        "dimensao", ["fidelidade_perfil", "plausibilidade_conquistas", "coerencia_interna"]
    )
    def test_as_rubricas_de_fatos_nao_mandam_verificar_fora_do_texto(self, dimensao):
        instrucoes = RUBRICAS_DE_COERENCIA[dimensao].instrucoes.lower()

        assert "não verifique fatos externamente" in instrucoes
