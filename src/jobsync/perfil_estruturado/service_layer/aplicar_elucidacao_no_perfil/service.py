"""Caso de uso: gravar no perfil os itens aprovados na edição guiada por ATS (JOB-0049).

Só grava quando o perfil tem `gravar_elucidacoes_no_perfil` ligado; desligado, devolve o perfil sem
mudança. Os itens são aplicados em memória e o perfil é salvo uma única vez, então um item inválido
não deixa gravação parcial. As skills novas das experiências também entram nas tecnologias gerais.
"""
from __future__ import annotations

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.perfil_estruturado.domain.exceptions import PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.domain.perfil_estruturado import Conquista, OrigemConquista, PerfilEstruturado
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil.dtos import (
    AplicarElucidacaoNoPerfilInputDto,
    ItemParaOPerfil,
)
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil.validator import (
    AplicarElucidacaoNoPerfilInputValidator,
)


class AplicarElucidacaoNoPerfil:
    def __init__(self, repositorio: PerfilEstruturadoRepository) -> None:
        self._repositorio = repositorio

    def executar(self, input_dto: AplicarElucidacaoNoPerfilInputDto) -> PerfilEstruturado:
        AplicarElucidacaoNoPerfilInputValidator.validar(input_dto)
        perfil = self._repositorio.buscar_por_perfil(input_dto.perfil_identificador)
        if perfil is None:
            raise PerfilEstruturadoNaoEncontrado()
        if not perfil.gravar_elucidacoes_no_perfil:
            return perfil
        atualizado = perfil
        for item in input_dto.itens:
            atualizado = self._aplicar(atualizado, input_dto.experiencia_indice, item)
        return self._repositorio.salvar(atualizado.com_tecnologias_das_experiencias())

    @staticmethod
    def _aplicar(perfil: PerfilEstruturado, indice: int, item: ItemParaOPerfil) -> PerfilEstruturado:
        texto = item.texto.strip()
        if item.destino is DestinoDoConteudo.RESPONSABILIDADE:
            return perfil.com_responsabilidade_na_experiencia(indice, texto)
        if item.destino is DestinoDoConteudo.SKILL:
            return perfil.com_skill_na_experiencia(indice, texto)
        if item.destino is DestinoDoConteudo.CONTEXTO:
            return perfil.com_contexto_na_experiencia(indice, texto)
        return AplicarElucidacaoNoPerfil._com_conquista(perfil, indice, texto)

    @staticmethod
    def _com_conquista(perfil: PerfilEstruturado, indice: int, texto: str) -> PerfilEstruturado:
        if 0 <= indice < len(perfil.experiencias) and perfil.experiencias[indice].conquistas_parecidas_com(texto):
            return perfil
        return perfil.com_conquista_na_experiencia(
            indice, Conquista(texto=texto, origem=OrigemConquista.ELUCIDACAO_ATS)
        )
