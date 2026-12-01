"""Testes do caso de uso SugerirTextoDeItem: melhora uma responsabilidade ou conquista a partir do rascunho."""
import pytest

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.melhorador_de_item_port import MelhoradorDeItemPort
from jobsync.curriculo.domain.refino import FocoRefino, PedidoRefino
from jobsync.curriculo.service_layer.sugerir_texto_de_item import (
    SugerirTextoDeItem,
    SugerirTextoDeItemInputDto,
)
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel
from jobsync.vaga import AnaliseVaga


def _contexto() -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga com code review.",
        idioma_alvo="pt",
        analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Vaga com code review."),
    )


def _experiencia() -> ExperienciaAdaptada:
    return ExperienciaAdaptada(
        cargo="Dev", empresa="Acme", periodo="2022", conquistas=("Reduzi o tempo em 40%.",),
        responsabilidades=("Manter APIs.",), skills=("Java",),
    )


def _dto(texto="Code reviews.", destino=DestinoDoConteudo.RESPONSABILIDADE, refino=PedidoRefino(), experiencia=None):
    return SugerirTextoDeItemInputDto(
        destino=destino,
        texto=texto,
        requisito="code reviews",
        experiencia=experiencia,
        contexto=_contexto(),
        refino=refino,
    )


class MelhoradorFake(MelhoradorDeItemPort):
    def __init__(self, resposta="Revisei o código dos colegas.", erro: Exception | None = None):
        self._resposta, self._erro, self.chamadas = resposta, erro, []

    def melhorar(self, destino, texto, requisito, experiencia, contexto, refino):
        self.chamadas.append((destino, texto, requisito, experiencia, contexto, refino))
        if self._erro:
            raise self._erro
        return self._resposta


def test_devolve_o_texto_melhorado_e_o_foco_da_tentativa():
    melhorador = MelhoradorFake()

    sugestao = SugerirTextoDeItem(melhorador).executar(_dto(refino=PedidoRefino(tentativa=2)))

    assert sugestao.valor == "Revisei o código dos colegas."
    assert sugestao.foco is FocoRefino.IMPACTO
    assert melhorador.chamadas[0][1] == "Code reviews."


def test_entrega_ao_melhorador_o_destino_a_experiencia_e_o_refino():
    melhorador = MelhoradorFake()
    experiencia = _experiencia()
    refino = PedidoRefino(tentativa=2, sugestoes_anteriores=("Outra versão.",))

    SugerirTextoDeItem(melhorador).executar(_dto(experiencia=experiencia, refino=refino))

    destino, _, requisito, enviada, _, enviado = melhorador.chamadas[0]
    assert (destino, requisito, enviada, enviado) == (
        DestinoDoConteudo.RESPONSABILIDADE, "code reviews", experiencia, refino,
    )


@pytest.mark.parametrize("destino", [DestinoDoConteudo.SKILL, DestinoDoConteudo.CONTEXTO])
def test_so_responsabilidade_e_conquista_tem_sugestao(destino):
    with pytest.raises(ValueError, match="responsabilidade ou conquista"):
        SugerirTextoDeItem(MelhoradorFake()).executar(_dto(destino=destino))


def test_texto_vazio_e_recusado_sem_chamar_a_ia():
    melhorador = MelhoradorFake()

    with pytest.raises(ValueError, match="Escreva o texto"):
        SugerirTextoDeItem(melhorador).executar(_dto(texto="   "))

    assert melhorador.chamadas == []


def test_texto_muito_grande_e_recusado():
    with pytest.raises(ValueError, match="limite"):
        SugerirTextoDeItem(MelhoradorFake()).executar(_dto(texto="a" * 5001))


def test_numero_que_o_candidato_nao_informou_e_recusado():
    melhorador = MelhoradorFake(resposta="Revisei código e reduzi o retrabalho em 35%.")

    with pytest.raises(ValueError, match="número"):
        SugerirTextoDeItem(melhorador).executar(_dto(experiencia=_experiencia()))


def test_numero_do_texto_ou_da_experiencia_e_aceito():
    melhorador = MelhoradorFake(resposta="Reduzi o tempo em 40% e revisei 10 PRs por semana.")

    sugestao = SugerirTextoDeItem(melhorador).executar(
        _dto(texto="Revisei 10 PRs por semana.", experiencia=_experiencia())
    )

    assert "40%" in sugestao.valor


def test_falha_da_ia_vira_indisponivel():
    with pytest.raises(SugestaoIAIndisponivel):
        SugerirTextoDeItem(MelhoradorFake(erro=RuntimeError("falhou"))).executar(_dto())
