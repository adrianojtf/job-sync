"""Caso de uso: gravar no perfil os itens aprovados na edição guiada por ATS (JOB-0049).

Só grava quando o perfil tem `gravar_elucidacoes_no_perfil` ligado; desligado, devolve o perfil sem
mudança. Os itens são aplicados em memória e o perfil é salvo uma única vez, então um item inválido
não deixa gravação parcial. As skills novas das experiências também entram nas tecnologias gerais.
"""
from __future__ import annotations

from jobsync.curriculo.domain.achado_ats import DestinoDoConteudo
from jobsync.perfil_estruturado.domain.exceptions import PerfilEstruturadoNaoEncontrado
from jobsync.perfil_estruturado.domain.perfil_estruturado import (
    Conquista,
    OrigemConquista,
    OrigemSkill,
    PerfilEstruturado,
)
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil.dtos import (
    AplicarElucidacaoNoPerfilInputDto,
    ItemParaOPerfil,
)
from jobsync.perfil_estruturado.service_layer.aplicar_elucidacao_no_perfil.validator import (
    AplicarElucidacaoNoPerfilInputValidator,
)
from jobsync.shared_kernel.domain.texto_normalizado import normalizar_texto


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
            if AplicarElucidacaoNoPerfil._existe(perfil, indice, item):
                return perfil.com_responsabilidade_substituida(indice, item.substitui, texto)
            return perfil.com_responsabilidade_na_experiencia(indice, texto)
        if item.destino is DestinoDoConteudo.SKILL:
            return perfil.com_skill_na_experiencia(indice, texto, OrigemSkill.ADICIONADA_ATS)
        if item.destino is DestinoDoConteudo.CONTEXTO:
            return perfil.com_contexto_na_experiencia(indice, texto)
        if AplicarElucidacaoNoPerfil._existe(perfil, indice, item):
            return perfil.com_conquista_substituida(
                indice, item.substitui, Conquista(texto=texto, origem=OrigemConquista.ELUCIDACAO_ATS)
            )
        return AplicarElucidacaoNoPerfil._com_conquista(perfil, indice, texto)

    @staticmethod
    def _existe(perfil: PerfilEstruturado, indice: int, item: ItemParaOPerfil) -> bool:
        """Se o item edita um existente que ainda está na experiência; senão ele entra como novo."""
        if not item.substitui or not 0 <= indice < len(perfil.experiencias):
            return False
        experiencia = perfil.experiencias[indice]
        if item.destino is DestinoDoConteudo.RESPONSABILIDADE:
            return experiencia.tem_responsabilidade(item.substitui)
        alvo = normalizar_texto(item.substitui)
        return any(normalizar_texto(conquista.texto) == alvo for conquista in experiencia.conquistas)

    @staticmethod
    def _com_conquista(perfil: PerfilEstruturado, indice: int, texto: str) -> PerfilEstruturado:
        if 0 <= indice < len(perfil.experiencias) and perfil.experiencias[indice].conquistas_parecidas_com(texto):
            return perfil
        return perfil.com_conquista_na_experiencia(
            indice, Conquista(texto=texto, origem=OrigemConquista.ELUCIDACAO_ATS)
        )
