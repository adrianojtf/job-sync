"""Testes dos casos de uso de elucidação guiada por ATS (JOB-0049)."""
import logging

import pytest

from jobsync.curriculo.domain.achado_ats import AchadoAts, DestinoDoConteudo, TipoDeEvidencia
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.elucidacao import ItemElucidado, PerguntaDeElucidacao, RespostaDoCandidato
from jobsync.curriculo.domain.elucidacao_ports import (
    GeradorDePerguntasDeElucidacaoPort,
    RedatorDeElucidacaoPort,
)
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.service_layer.gerar_perguntas_de_elucidacao import (
    GerarPerguntasDeElucidacao,
    GerarPerguntasDeElucidacaoInputDto,
)
from jobsync.curriculo.service_layer.redigir_elucidacao import RedigirElucidacao, RedigirElucidacaoInputDto
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel
from jobsync.vaga import AnaliseVaga


def _achado(destino=DestinoDoConteudo.RESPONSABILIDADE) -> AchadoAts:
    return AchadoAts("Kafka", False, destino, TipoDeEvidencia.USO, 0)


def _contexto() -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga com Kafka.",
        idioma_alvo="pt",
        analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Vaga com Kafka."),
    )


def _experiencia(**overrides) -> ExperienciaAdaptada:
    dados = dict(
        cargo="Dev", empresa="Acme", periodo="2022 - Atual", conquistas=("Reduzi custos em 20%.",),
        contexto="Time de pagamentos.", responsabilidades=("Manter APIs.",), skills=("Java",),
    )
    dados.update(overrides)
    return ExperienciaAdaptada(**dados)


class GeradorFake(GeradorDePerguntasDeElucidacaoPort):
    def __init__(self, perguntas=(), erro: Exception | None = None):
        self._perguntas, self._erro, self.chamadas = perguntas, erro, []

    def gerar(self, achado, experiencia, contexto):
        self.chamadas.append((achado, experiencia, contexto))
        if self._erro:
            raise self._erro
        return self._perguntas


class RedatorFake(RedatorDeElucidacaoPort):
    def __init__(self, itens=(), erro: Exception | None = None):
        self._itens, self._erro, self.chamadas = itens, erro, []

    def redigir(self, achado, experiencia, respostas, contexto):
        self.chamadas.append((achado, experiencia, respostas, contexto))
        if self._erro:
            raise self._erro
        return self._itens


class TestGerarPerguntasDeElucidacao:
    def test_devolve_as_perguntas_da_porta_aplicando_as_regras_do_destino(self):
        gerador = GeradorFake(
            (PerguntaDeElucidacao("Como usou Kafka?"), PerguntaDeElucidacao("Houve resultado?", obrigatoria=False))
        )
        entrada = GerarPerguntasDeElucidacaoInputDto(_achado(DestinoDoConteudo.SKILL), _experiencia(), _contexto())

        perguntas = GerarPerguntasDeElucidacao(gerador).executar(entrada)

        assert [p.texto for p in perguntas] == ["Como usou Kafka?"]

    def test_entrega_achado_experiencia_e_contexto_a_porta(self):
        gerador = GeradorFake((PerguntaDeElucidacao("Como usou Kafka?"),))
        entrada = GerarPerguntasDeElucidacaoInputDto(_achado(), _experiencia(), _contexto())

        GerarPerguntasDeElucidacao(gerador).executar(entrada)

        assert gerador.chamadas == [(entrada.achado, entrada.experiencia, entrada.contexto)]

    def test_aceita_achado_sem_experiencia(self):
        gerador = GeradorFake((PerguntaDeElucidacao("Onde usou Kafka?"),))
        entrada = GerarPerguntasDeElucidacaoInputDto(_achado(), None, _contexto())

        assert GerarPerguntasDeElucidacao(gerador).executar(entrada)[0].texto == "Onde usou Kafka?"

    @pytest.mark.parametrize("erro", [RuntimeError("falhou"), ValueError("formato")])
    def test_falha_da_ia_vira_sugestao_indisponivel(self, erro):
        entrada = GerarPerguntasDeElucidacaoInputDto(_achado(), _experiencia(), _contexto())

        with pytest.raises(SugestaoIAIndisponivel):
            GerarPerguntasDeElucidacao(GeradorFake(erro=erro)).executar(entrada)

    def test_resposta_da_ia_sem_pergunta_obrigatoria_vira_sugestao_indisponivel(self):
        entrada = GerarPerguntasDeElucidacaoInputDto(_achado(), _experiencia(), _contexto())

        with pytest.raises(SugestaoIAIndisponivel):
            GerarPerguntasDeElucidacao(GeradorFake(())).executar(entrada)


def _respostas(*textos: str) -> tuple[RespostaDoCandidato, ...]:
    return tuple(RespostaDoCandidato(f"Pergunta {n}?", texto) for n, texto in enumerate(textos))


class TestRedigirElucidacao:
    def test_devolve_os_itens_da_porta(self):
        item = ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka em eventos de pagamento.")
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Em eventos de pagamento."), _contexto())

        itens = RedigirElucidacao(RedatorFake((item,))).executar(entrada)

        assert itens == (item,)

    def test_edita_item_existente_quando_a_ia_aponta_o_texto_que_substitui(self):
        item = ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Mantive APIs com Kafka.", "Manter APIs.")
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Usei Kafka."), _contexto())

        itens = RedigirElucidacao(RedatorFake((item,))).executar(entrada)

        assert itens == (item,)

    def test_substituicao_de_item_que_a_experiencia_nao_tem_vira_item_novo(self):
        item = ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka.", "Item inventado.")
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Usei Kafka."), _contexto())

        itens = RedigirElucidacao(RedatorFake((item,))).executar(entrada)

        assert itens == (ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka."),)

    def test_sem_experiencia_nenhum_item_substitui_outro(self):
        item = ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka.", "Manter APIs.")
        entrada = RedigirElucidacaoInputDto(_achado(), None, _respostas("Usei Kafka."), _contexto())

        itens = RedigirElucidacao(RedatorFake((item,))).executar(entrada)

        assert itens[0].substitui is None

    def test_envia_a_porta_so_as_respostas_preenchidas(self):
        redator = RedatorFake((ItemElucidado(DestinoDoConteudo.SKILL, "Kafka"),))
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Usei em eventos.", "  "), _contexto())

        RedigirElucidacao(redator).executar(entrada)

        assert [r.resposta for r in redator.chamadas[0][2]] == ["Usei em eventos."]

    def test_sem_nenhuma_resposta_preenchida_levanta_erro_sem_chamar_a_ia(self):
        redator = RedatorFake()
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("  ", ""), _contexto())

        with pytest.raises(ValueError, match="resposta"):
            RedigirElucidacao(redator).executar(entrada)

        assert redator.chamadas == []

    def test_descarta_item_com_numero_que_o_candidato_nao_informou_e_registra_em_log(self, caplog):
        bom = ItemElucidado(DestinoDoConteudo.RESPONSABILIDADE, "Usei Kafka em eventos.")
        ruim = ItemElucidado(DestinoDoConteudo.CONQUISTA, "Reduzi a latência em 45%.")
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Usei em eventos."), _contexto())

        with caplog.at_level(logging.WARNING):
            itens = RedigirElucidacao(RedatorFake((bom, ruim))).executar(entrada)

        assert itens == (bom,)
        assert "descartados=1" in caplog.text

    def test_numero_da_experiencia_original_vale_como_fonte(self):
        item = ItemElucidado(DestinoDoConteudo.CONQUISTA, "Reduzi custos em 20% usando Kafka.")
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Usei Kafka."), _contexto())

        assert RedigirElucidacao(RedatorFake((item,))).executar(entrada) == (item,)

    def test_nao_propoe_skill_que_a_experiencia_ja_tem(self):
        java = ItemElucidado(DestinoDoConteudo.SKILL, "java")
        kafka = ItemElucidado(DestinoDoConteudo.SKILL, "Kafka")
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Java e Kafka."), _contexto())

        assert RedigirElucidacao(RedatorFake((java, kafka))).executar(entrada) == (kafka,)

    def test_sem_experiencia_so_a_resposta_vale_como_fonte_de_numeros(self):
        item = ItemElucidado(DestinoDoConteudo.CONQUISTA, "Reduzi custos em 20%.")
        entrada = RedigirElucidacaoInputDto(_achado(), None, _respostas("Usei Kafka."), _contexto())

        assert RedigirElucidacao(RedatorFake((item,))).executar(entrada) == ()

    @pytest.mark.parametrize("erro", [RuntimeError("falhou"), ValueError("formato")])
    def test_falha_da_ia_vira_sugestao_indisponivel(self, erro):
        entrada = RedigirElucidacaoInputDto(_achado(), _experiencia(), _respostas("Usei."), _contexto())

        with pytest.raises(SugestaoIAIndisponivel):
            RedigirElucidacao(RedatorFake(erro=erro)).executar(entrada)
