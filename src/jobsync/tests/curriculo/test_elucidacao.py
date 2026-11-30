"""Testes das regras de domínio da elucidação guiada por ATS (JOB-0049)."""
import pytest

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.elucidacao import (
    LIMITE_DE_ITENS,
    LIMITE_DE_PERGUNTAS,
    ItemElucidado,
    PerguntaDeElucidacao,
    RespostaDoCandidato,
    itens_novos,
    perguntas_do_achado,
    separar_itens_com_numero_inventado,
)


def _item(destino: DestinoDoConteudo, texto: str) -> ItemElucidado:
    return ItemElucidado(destino, texto)


class TestPerguntaDeElucidacao:
    def test_apara_o_texto(self):
        assert PerguntaDeElucidacao("  Como usou Kafka?  ").texto == "Como usou Kafka?"

    def test_padrao_e_obrigatoria(self):
        assert PerguntaDeElucidacao("Como usou Kafka?").obrigatoria is True

    @pytest.mark.parametrize("texto", ["", "   "])
    def test_texto_vazio_levanta_erro(self, texto):
        with pytest.raises(ValueError):
            PerguntaDeElucidacao(texto)


class TestRespostaDoCandidato:
    def test_apara_pergunta_e_resposta(self):
        resposta = RespostaDoCandidato(" Como usou? ", "  Em eventos de pagamento.  ")

        assert (resposta.pergunta, resposta.resposta) == ("Como usou?", "Em eventos de pagamento.")

    def test_resposta_em_branco_e_permitida(self):
        assert RespostaDoCandidato("Qual o resultado?", "  ").resposta == ""


class TestItemElucidado:
    def test_apara_o_texto(self):
        assert _item(DestinoDoConteudo.SKILL, " Kafka ").texto == "Kafka"

    def test_texto_vazio_levanta_erro(self):
        with pytest.raises(ValueError):
            _item(DestinoDoConteudo.SKILL, "  ")


class TestPerguntasDoAchado:
    def test_mantem_a_opcional_so_quando_o_destino_e_responsabilidade(self):
        perguntas = (
            PerguntaDeElucidacao("Como usou Kafka?"),
            PerguntaDeElucidacao("Houve um resultado mensurável?", obrigatoria=False),
        )

        em_responsabilidade = perguntas_do_achado(DestinoDoConteudo.RESPONSABILIDADE, perguntas)
        em_skill = perguntas_do_achado(DestinoDoConteudo.SKILL, perguntas)

        assert em_responsabilidade == perguntas
        assert em_skill == (perguntas[0],)

    def test_corta_no_limite_de_perguntas_mantendo_a_ordem(self):
        perguntas = tuple(PerguntaDeElucidacao(f"Pergunta {n}?") for n in range(LIMITE_DE_PERGUNTAS + 2))

        resultado = perguntas_do_achado(DestinoDoConteudo.CONQUISTA, perguntas)

        assert resultado == perguntas[:LIMITE_DE_PERGUNTAS]

    def test_remove_perguntas_repetidas(self):
        perguntas = (PerguntaDeElucidacao("Como usou Kafka?"), PerguntaDeElucidacao("como usou kafka"))

        assert len(perguntas_do_achado(DestinoDoConteudo.SKILL, perguntas)) == 1

    def test_sem_nenhuma_obrigatoria_levanta_erro(self):
        with pytest.raises(ValueError, match="pergunta"):
            perguntas_do_achado(
                DestinoDoConteudo.RESPONSABILIDADE,
                (PerguntaDeElucidacao("Houve resultado?", obrigatoria=False),),
            )

    def test_sem_perguntas_levanta_erro(self):
        with pytest.raises(ValueError, match="pergunta"):
            perguntas_do_achado(DestinoDoConteudo.SKILL, ())


class TestSepararItensComNumeroInventado:
    def test_aceita_item_sem_numero(self):
        item = _item(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka para eventos de pagamento.")

        aceitos, descartados = separar_itens_com_numero_inventado((item,), ("Usei Kafka.",))

        assert (aceitos, descartados) == ((item,), ())

    def test_aceita_numero_que_o_candidato_informou(self):
        item = _item(DestinoDoConteudo.CONQUISTA, "Reduzi a latência em 30% com Kafka.")

        aceitos, _ = separar_itens_com_numero_inventado((item,), ("A latência caiu 30%.",))

        assert aceitos == (item,)

    def test_descarta_numero_que_ninguem_informou(self):
        item = _item(DestinoDoConteudo.CONQUISTA, "Reduzi a latência em 40% com Kafka.")

        aceitos, descartados = separar_itens_com_numero_inventado((item,), ("A latência caiu 30%.",))

        assert (aceitos, descartados) == ((), (item,))

    def test_ignora_separadores_ao_comparar_numeros(self):
        item = _item(DestinoDoConteudo.CONQUISTA, "Atendi 1.000 usuários.")

        aceitos, _ = separar_itens_com_numero_inventado((item,), ("Atendia 1000 usuários.",))

        assert aceitos == (item,)

    def test_numero_na_fonte_de_origem_da_experiencia_vale(self):
        item = _item(DestinoDoConteudo.RESPONSABILIDADE, "Mantive o sistema desde 2022.")

        aceitos, _ = separar_itens_com_numero_inventado((item,), ("Trabalho aqui desde 2022 - Atual",))

        assert aceitos == (item,)

    def test_descarta_somente_o_item_com_numero_inventado(self):
        bom = _item(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka.")
        ruim = _item(DestinoDoConteudo.CONQUISTA, "Aumentei a receita em 12%.")

        aceitos, descartados = separar_itens_com_numero_inventado((bom, ruim), ("Usei Kafka.",))

        assert (aceitos, descartados) == ((bom,), (ruim,))


class TestItensNovos:
    def test_remove_skill_ja_presente_ignorando_caixa_e_espacos(self):
        skill = _item(DestinoDoConteudo.SKILL, "  kafka ")
        outro = _item(DestinoDoConteudo.SKILL, "Redis")

        assert itens_novos((skill, outro), skills_existentes=("Kafka", "Java")) == (outro,)

    def test_remove_item_repetido_do_mesmo_destino(self):
        a = _item(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka.")
        b = _item(DestinoDoConteudo.RESPONSABILIDADE, "usei kafka")

        assert itens_novos((a, b), skills_existentes=()) == (a,)

    def test_mesmo_texto_em_destinos_diferentes_e_mantido(self):
        a = _item(DestinoDoConteudo.RESPONSABILIDADE, "Kafka")
        b = _item(DestinoDoConteudo.SKILL, "Kafka")

        assert itens_novos((a, b), skills_existentes=()) == (a, b)

    def test_corta_no_limite_de_itens(self):
        itens = tuple(_item(DestinoDoConteudo.RESPONSABILIDADE, f"Responsabilidade {n}.") for n in range(LIMITE_DE_ITENS + 3))

        assert itens_novos(itens, skills_existentes=()) == itens[:LIMITE_DE_ITENS]
