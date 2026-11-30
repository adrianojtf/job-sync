"""Testes do caso de uso ProporEncaixeDeSkill (JOB-0050)."""
import logging

import pytest

from jobsync.curriculo.domain.adicao_de_skill import ExperienciaParaEncaixe, PropostaDeEncaixe
from jobsync.curriculo.domain.contexto_vaga import ContextoVaga
from jobsync.curriculo.domain.encaixador_de_skill_port import EncaixadorDeSkillPort
from jobsync.curriculo.service_layer.propor_encaixe_de_skill import (
    ProporEncaixeDeSkill,
    ProporEncaixeDeSkillInputDto,
)
from jobsync.curriculo.service_layer.sugestao_ia_indisponivel import SugestaoIAIndisponivel
from jobsync.vaga import AnaliseVaga


class EncaixadorFake(EncaixadorDeSkillPort):
    def __init__(self, propostas=(), erro: Exception | None = None):
        self._propostas, self._erro, self.chamadas = propostas, erro, []

    def propor(self, skill, experiencias, contexto):
        self.chamadas.append((skill, experiencias, contexto))
        if self._erro:
            raise self._erro
        return self._propostas


def _contexto() -> ContextoVaga:
    return ContextoVaga(
        descricao_vaga="Vaga com Redis.",
        idioma_alvo="pt",
        analise_vaga=AnaliseVaga(requisitos=(), ambiguidade=(), texto_original="Vaga com Redis."),
    )


def _experiencias() -> tuple[ExperienciaParaEncaixe, ...]:
    return (
        ExperienciaParaEncaixe(0, "Dev", "Acme", ("Mantive APIs de pagamento.", "Revisei código.")),
        ExperienciaParaEncaixe(1, "QA", "Beta", ("Automatizei testes.",)),
    )


def _entrada(experiencias=None, skill="Redis") -> ProporEncaixeDeSkillInputDto:
    return ProporEncaixeDeSkillInputDto(
        skill=skill, experiencias=_experiencias() if experiencias is None else experiencias, contexto=_contexto()
    )


def _executar(propostas=(), **kwargs):
    encaixador = EncaixadorFake(propostas)
    return ProporEncaixeDeSkill(encaixador).executar(_entrada(**kwargs)), encaixador


class TestProporEncaixeDeSkill:
    def test_devolve_a_proposta_valida(self):
        proposta = PropostaDeEncaixe(0, 0, "x", "Mantive APIs de pagamento usando Redis.")

        resultado, _ = _executar((proposta,))

        assert resultado == (PropostaDeEncaixe(0, 0, "Mantive APIs de pagamento.", "Mantive APIs de pagamento usando Redis."),)

    def test_o_original_vem_do_dado_enviado_e_nao_da_ia(self):
        proposta = PropostaDeEncaixe(1, 0, "texto inventado pela IA", "Automatizei testes com Redis.")

        resultado, _ = _executar((proposta,))

        assert resultado[0].original == "Automatizei testes."

    def test_sem_experiencia_marcada_nao_chama_a_ia(self):
        resultado, encaixador = _executar(experiencias=())

        assert resultado == ()
        assert encaixador.chamadas == []

    def test_so_envia_a_ia_as_experiencias_com_responsabilidade(self):
        sem_responsabilidade = ExperienciaParaEncaixe(2, "PM", "Gama", ())
        _, encaixador = _executar(experiencias=(*_experiencias(), sem_responsabilidade))

        assert [e.indice for e in encaixador.chamadas[0][1]] == [0, 1]

    def test_experiencias_sem_nenhuma_responsabilidade_nao_chamam_a_ia(self):
        _, encaixador = _executar(experiencias=(ExperienciaParaEncaixe(0, "Dev", "Acme", ()),))

        assert encaixador.chamadas == []

    @pytest.mark.parametrize(
        "proposta",
        [
            PropostaDeEncaixe(5, 0, "x", "Mantive APIs de pagamento usando Redis."),
            PropostaDeEncaixe(0, 9, "x", "Mantive APIs de pagamento usando Redis."),
        ],
    )
    def test_descarta_indice_inexistente(self, proposta):
        resultado, _ = _executar((proposta,))

        assert resultado == ()

    def test_descarta_reescrita_que_reprova_na_guarda_e_registra_em_log(self, caplog):
        proposta = PropostaDeEncaixe(0, 0, "x", "Mantive APIs de pagamento para 500 clientes com Redis.")

        with caplog.at_level(logging.WARNING):
            resultado, _ = _executar((proposta,))

        assert resultado == ()
        assert "descartadas=1" in caplog.text

    def test_mantem_so_uma_proposta_por_experiencia(self):
        primeira = PropostaDeEncaixe(0, 0, "x", "Mantive APIs de pagamento usando Redis.")
        segunda = PropostaDeEncaixe(0, 1, "x", "Revisei código com Redis.")

        resultado, _ = _executar((primeira, segunda))

        assert resultado == (PropostaDeEncaixe(0, 0, "Mantive APIs de pagamento.", primeira.reescrita),)

    def test_uma_proposta_por_experiencia_marcada(self):
        a = PropostaDeEncaixe(0, 1, "x", "Revisei código com Redis.")
        b = PropostaDeEncaixe(1, 0, "x", "Automatizei testes com Redis.")

        resultado, _ = _executar((a, b))

        assert [p.indice_experiencia for p in resultado] == [0, 1]

    def test_entrega_a_skill_e_o_contexto_a_porta(self):
        _, encaixador = _executar()

        assert encaixador.chamadas[0][0] == "Redis"
        assert encaixador.chamadas[0][2] == _contexto()

    @pytest.mark.parametrize("skill", ["", "   "])
    def test_skill_vazia_levanta_erro_sem_chamar_a_ia(self, skill):
        encaixador = EncaixadorFake()

        with pytest.raises(ValueError, match="skill"):
            ProporEncaixeDeSkill(encaixador).executar(_entrada(skill=skill))

        assert encaixador.chamadas == []

    @pytest.mark.parametrize("erro", [RuntimeError("falhou"), ValueError("formato")])
    def test_falha_da_ia_vira_sugestao_indisponivel(self, erro):
        with pytest.raises(SugestaoIAIndisponivel):
            ProporEncaixeDeSkill(EncaixadorFake(erro=erro)).executar(_entrada())
