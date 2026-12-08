import logging
from datetime import date

import pytest

from jobsync.curriculo.domain.experiencia_adaptada import ExperienciaAdaptada
from jobsync.curriculo.domain.pendencia_do_curriculo import CodigoDePendencia
from jobsync.curriculo.domain.perfil_de_origem import PerfilDeOrigem
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.curriculo.domain.curriculo import SecaoCurriculo, TipoSecao
from jobsync.curriculo.domain.rascunho_curriculo_adaptado import RascunhoCurriculoAdaptado
from jobsync.curriculo.service_layer.auditar_curriculo_adaptado import (
    AuditarCurriculoAdaptado,
    AuditarCurriculoInputDto,
)
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado import PerfilDeOrigemNaoEncontrado
from jobsync.vaga.domain.analise_vaga import (
    AnaliseVaga,
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    OrigemRequisitoTecnico,
    RequisitoTecnico,
    TipoRequisitoTecnico,
)


class PerfisFake(PerfilDeOrigemPort):
    def __init__(self, perfil):
        self._perfil = perfil
        self.consultas = []

    def buscar(self, perfil_identificador):
        self.consultas.append(perfil_identificador)
        return self._perfil


def _perfil():
    return PerfilDeOrigem(
        termos_pessoais=(), resumo_profissional="Engenheira.", experiencias=(), tecnologias=("Java",)
    )


def _analise():
    return AnaliseVaga(
        requisitos=(
            RequisitoTecnico(
                nome="Kafka",
                categoria=CategoriaRequisitoTecnico.TECNOLOGIA,
                tipo=TipoRequisitoTecnico.EXPLICITO,
                origem=OrigemRequisitoTecnico.DESCRICAO_VAGA,
                importancia=ImportanciaRequisito.OBRIGATORIO,
                importancia_incerta=False,
            ),
        ),
        ambiguidade=(),
        texto_original="Vaga com Kafka.",
    )


def _rascunho(estruturado=True):
    return RascunhoCurriculoAdaptado(
        nome_completo="Ana Souza",
        email="ana@ex.com",
        linkedin="",
        secoes=(SecaoCurriculo(TipoSecao.PERFIL, "Perfil", "Engenheira."),),
        experiencias=(
            (ExperienciaAdaptada("Dev", "Acme", "2020 - 2022", ("Reduzi custos em 30%.",)),) if estruturado else None
        ),
    )


def _entrada(**campos):
    base = {
        "perfil_identificador": "perfil-1",
        "rascunho": _rascunho(),
        "analise_vaga": _analise(),
        "data_referencia": date(2026, 5, 1),
    }
    return AuditarCurriculoInputDto(**{**base, **campos})


class TestAuditarCurriculoAdaptado:
    def test_audita_o_rascunho_contra_o_perfil_do_servidor(self):
        perfis = PerfisFake(_perfil())

        pendencias = AuditarCurriculoAdaptado(perfis).executar(_entrada())

        assert perfis.consultas == ["perfil-1"]
        assert [p.codigo for p in pendencias] == [CodigoDePendencia.OBRIGATORIO_SEM_EVIDENCIA]

    def test_perfil_inexistente_levanta_perfil_nao_encontrado(self):
        with pytest.raises(PerfilDeOrigemNaoEncontrado):
            AuditarCurriculoAdaptado(PerfisFake(None)).executar(_entrada())

    def test_rascunho_sem_experiencias_estruturadas_e_recusado(self):
        with pytest.raises(ValueError, match="experiências estruturadas"):
            AuditarCurriculoAdaptado(PerfisFake(_perfil())).executar(_entrada(rascunho=_rascunho(estruturado=False)))

    def test_perfil_em_branco_e_recusado(self):
        with pytest.raises(ValueError, match="perfil"):
            AuditarCurriculoAdaptado(PerfisFake(_perfil())).executar(_entrada(perfil_identificador="  "))

    def test_o_log_traz_so_contagens(self, caplog):
        with caplog.at_level(logging.INFO):
            AuditarCurriculoAdaptado(PerfisFake(_perfil())).executar(_entrada())

        mensagens = " ".join(r.getMessage() for r in caplog.records)
        assert "OBRIGATORIO_SEM_EVIDENCIA=1" in mensagens
        assert "Kafka" not in mensagens and "Engenheira" not in mensagens
