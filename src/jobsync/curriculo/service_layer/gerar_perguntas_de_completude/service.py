"""Caso de uso: perguntar ao usuário o que falta no perfil, sem IA e sem inferir nada (JOB-0053).

Nada é persistido e nenhuma resposta é pressuposta: as perguntas saem do perfil e da vaga, e a
gravação só acontece depois da confirmação do usuário, em outro caso de uso.
"""
from __future__ import annotations

from jobsync.curriculo.domain.auditoria_do_curriculo import AuditoriaDoCurriculo
from jobsync.curriculo.domain.completude_do_perfil import PerguntaDeCompletude, perguntas_de_completude
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.curriculo.service_layer.avaliar_coerencia_curriculo_adaptado.exceptions import (
    PerfilDeOrigemNaoEncontrado,
)
from jobsync.curriculo.service_layer.gerar_perguntas_de_completude.dtos import GerarPerguntasDeCompletudeInputDto


class GerarPerguntasDeCompletude:
    def __init__(self, perfis: PerfilDeOrigemPort, auditoria: AuditoriaDoCurriculo | None = None) -> None:
        self._perfis = perfis
        self._auditoria = auditoria or AuditoriaDoCurriculo()

    def executar(self, input_dto: GerarPerguntasDeCompletudeInputDto) -> tuple[PerguntaDeCompletude, ...]:
        perfil = self._perfis.buscar(input_dto.perfil_identificador)
        if perfil is None:
            raise PerfilDeOrigemNaoEncontrado()
        sem_versao = self._auditoria.tecnologias_com_versao_nao_citada(perfil, input_dto.analise_vaga)
        return perguntas_de_completude(perfil.experiencias, sem_versao)
