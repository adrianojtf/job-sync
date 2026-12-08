"""Resolução do currículo pré-montado a partir do perfil estruturado, comum aos routers."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import HTTPException, status

from jobsync.curriculo import Curriculo, ExperienciaParaAvaliacao
from jobsync.curriculo.domain.lacuna_da_vaga import HistoricoDoCandidato
from jobsync.curriculo.domain.perfil_de_origem import IdiomaDoPerfil, PerfilDeOrigem
from jobsync.curriculo.domain.perfil_de_origem_port import PerfilDeOrigemPort
from jobsync.entrypoints.api.schemas.curriculo import RascunhoCurriculoAdaptadoSchema
from jobsync.curriculo_adaptado.domain.exceptions import CurriculoAdaptadoNaoEncontrado
from jobsync.curriculo_adaptado.service_layer.buscar_curriculo_adaptado import (
    BuscarCurriculoAdaptado,
)
from jobsync.perfil_estruturado.domain.montar_curriculo_do_perfil_estruturado_service import (
    NIVEL_LABEL,
    MontarCurriculoDoPerfilEstruturado,
)
from jobsync.perfil_estruturado.domain.perfil_estruturado import OrigemSkill, PerfilEstruturado, TipoExperiencia
from jobsync.perfil_estruturado.domain.perfil_estruturado_repository import PerfilEstruturadoRepository
from jobsync.perfil_estruturado.service_layer.buscar_perfil_estruturado.service import (
    BuscarPerfilEstruturado,
)


def buscar_perfil_estruturado(
    perfil_identificador: str | None,
    buscar_perfil: BuscarPerfilEstruturado,
) -> PerfilEstruturado | None:
    """Retorna o perfil informado, None sem identificador, ou 422 se ele não existir."""
    if not perfil_identificador:
        return None
    perfil = buscar_perfil.executar(perfil_identificador)
    if perfil is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Perfil estruturado não encontrado.",
        )
    return perfil


def montar_curriculo_pre_montado(perfil: PerfilEstruturado | None) -> Curriculo | None:
    """Monta o currículo do perfil, ou 422 se o perfil não tiver conteúdo suficiente."""
    if perfil is None:
        return None
    curriculo = MontarCurriculoDoPerfilEstruturado().executar(perfil)
    if curriculo is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Perfil estruturado não possui conteúdo suficiente.",
        )
    return curriculo


def experiencias_do_perfil(
    perfil: PerfilEstruturado | None,
) -> tuple[ExperienciaParaAvaliacao, ...] | None:
    if perfil is None or not perfil.experiencias:
        return None
    return tuple(
        ExperienciaParaAvaliacao(
            cargo=experiencia.cargo,
            empresa=experiencia.empresa,
            periodo=experiencia.periodo,
            descricao=experiencia.descricao,
            conquistas=tuple(conquista.texto for conquista in experiencia.conquistas),
            contexto=experiencia.contexto,
            responsabilidades=experiencia.responsabilidades,
            skills=experiencia.nomes_das_skills,
            projeto_pessoal=experiencia.tipo == TipoExperiencia.PROJETO_PESSOAL,
            produtos=experiencia.produtos,
            skills_informadas=tuple(
                skill.nome for skill in experiencia.skills if skill.origem == OrigemSkill.INFORMADA
            ),
        )
        for experiencia in perfil.experiencias
    )


def historico_do_candidato(perfil: PerfilEstruturado) -> HistoricoDoCandidato:
    """O histórico que o domínio de currículo compara com a vaga, sem importar o modelo do perfil."""
    return HistoricoDoCandidato(
        resumo=perfil.resumo_profissional,
        experiencias=experiencias_do_perfil(perfil) or (),
        tecnologias=tuple(perfil.tecnologias),
    )


def perfil_de_origem_do_perfil(perfil: PerfilEstruturado) -> PerfilDeOrigem:
    """O perfil estruturado na linguagem do domínio de currículo: o que a avaliação e a auditoria leem."""
    return PerfilDeOrigem(
        termos_pessoais=tuple(
            termo for termo in (perfil.nome_completo, perfil.email, perfil.linkedin) if termo and termo.strip()
        ),
        resumo_profissional=perfil.resumo_profissional,
        experiencias=experiencias_do_perfil(perfil) or (),
        tecnologias=tuple(perfil.tecnologias),
        idiomas=tuple(
            IdiomaDoPerfil(idioma.idioma, NIVEL_LABEL[idioma.nivel.name], idioma.nivel_cefr)
            for idioma in perfil.idiomas
        ),
        titulo_profissional=perfil.titulo_profissional,
    )


class PerfilDeOrigemDoPerfilEstruturado(PerfilDeOrigemPort):
    """Entrega ao domínio de currículo o perfil estruturado do candidato, sem expor o modelo do perfil."""

    def __init__(self, repositorio: PerfilEstruturadoRepository) -> None:
        self._repositorio = repositorio

    def buscar(self, perfil_identificador: str) -> PerfilDeOrigem | None:
        perfil = self._repositorio.buscar_por_perfil(perfil_identificador)
        if perfil is None:
            return None
        return perfil_de_origem_do_perfil(perfil)


@dataclass(frozen=True)
class FonteDoCurriculo:
    """Currículo de partida já montado (None quando a fonte é um PDF) e as experiências a reescrever."""

    curriculo: Curriculo | None
    experiencias: tuple[ExperienciaParaAvaliacao, ...] | None
    perfil_de_origem: PerfilDeOrigem | None = None
    """O perfil estruturado de partida, quando há um; a auditoria o usa como base de evidência."""


def curriculo_do_rascunho_em_edicao(
    rascunho: RascunhoCurriculoAdaptadoSchema, idioma_alvo: str
) -> tuple[Curriculo, tuple[str, ...]]:
    """O currículo e os rótulos das experiências do rascunho em edição, ou 422 se ele for inválido."""
    try:
        domino = rascunho.to_domain()
        return domino.para_curriculo(idioma_alvo), domino.rotulos_das_experiencias()
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(erro))


def resolver_fonte_do_curriculo(
    perfil_identificador: str | None,
    curriculo_adaptado_id: str | None,
    pdf_base64: str | None,
    buscar_perfil: BuscarPerfilEstruturado,
    buscar_adaptado: BuscarCurriculoAdaptado,
) -> FonteDoCurriculo:
    """Escolhe a fonte do pedido: um currículo adaptado salvo ou o perfil estruturado (ou o PDF)."""
    if not curriculo_adaptado_id:
        perfil = buscar_perfil_estruturado(perfil_identificador, buscar_perfil)
        return FonteDoCurriculo(
            montar_curriculo_pre_montado(perfil),
            experiencias_do_perfil(perfil),
            None if perfil is None else perfil_de_origem_do_perfil(perfil),
        )
    if pdf_base64:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe só uma fonte: curriculo_adaptado_id ou pdf_base64.",
        )
    if not perfil_identificador:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe perfil_identificador junto com curriculo_adaptado_id.",
        )
    try:
        adaptado = buscar_adaptado.executar(curriculo_adaptado_id, perfil_identificador)
    except CurriculoAdaptadoNaoEncontrado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Currículo adaptado não encontrado."
        )
    return FonteDoCurriculo(adaptado.como_curriculo_base(), adaptado.experiencias_para_adaptacao())
