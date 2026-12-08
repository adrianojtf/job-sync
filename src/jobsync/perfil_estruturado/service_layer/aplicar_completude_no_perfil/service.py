"""Caso de uso: gravar no perfil o que o usuário confirmou nas perguntas de completude (JOB-0053).

Só grava com a confirmação do usuário e com `gravar_elucidacoes_no_perfil` ligado; desligado, devolve
o perfil sem mudança. Tudo é aplicado em memória e o perfil é salvo uma vez, sem gravação parcial.
Framework e versão entram como skill com a origem INFORMADA: foi o usuário quem as atestou.
"""
from __future__ import annotations

import re

from jobsync.curriculo.domain.completude_do_perfil import TipoDePerguntaDeCompletude
from jobsync.perfil_estruturado.domain.exceptions import PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.domain.perfil_estruturado import OrigemSkill, PerfilEstruturado
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil.dtos import (
    AplicarCompletudeNoPerfilInputDto,
    RespostaDeCompletude,
)
from jobsync.perfil_estruturado.service_layer.aplicar_completude_no_perfil.validator import (
    AplicarCompletudeNoPerfilInputValidator,
)

_SEPARADOR_DE_PRODUTOS = re.compile(r"[,;\n]")


class AplicarCompletudeNoPerfil:
    def __init__(self, repositorio: PerfilEstruturadoRepository) -> None:
        self._repositorio = repositorio

    def executar(self, input_dto: AplicarCompletudeNoPerfilInputDto) -> PerfilEstruturado:
        AplicarCompletudeNoPerfilInputValidator.validar(input_dto)
        perfil = self._repositorio.buscar_por_perfil(input_dto.perfil_identificador)
        if perfil is None:
            raise PerfilEstruturadoNaoEncontrado()
        if not perfil.gravar_elucidacoes_no_perfil:
            return perfil
        atualizado = perfil
        for resposta in input_dto.respostas:
            atualizado = self._aplicar(atualizado, resposta)
        return self._repositorio.salvar(atualizado.com_tecnologias_das_experiencias())

    @staticmethod
    def _aplicar(perfil: PerfilEstruturado, resposta: RespostaDeCompletude) -> PerfilEstruturado:
        texto = resposta.resposta.strip()
        indice = resposta.experiencia_indice
        if resposta.tipo is TipoDePerguntaDeCompletude.PRODUTOS:
            produtos = tuple(p.strip() for p in _SEPARADOR_DE_PRODUTOS.split(texto) if p.strip())
            return perfil.com_produtos_na_experiencia(indice, produtos)
        if resposta.tipo is TipoDePerguntaDeCompletude.FRAMEWORK_DO_CARGO:
            return perfil.com_skill_na_experiencia(indice, texto, OrigemSkill.INFORMADA)
        return perfil.com_versao_na_skill(indice, (resposta.tecnologia or "").strip(), texto)
