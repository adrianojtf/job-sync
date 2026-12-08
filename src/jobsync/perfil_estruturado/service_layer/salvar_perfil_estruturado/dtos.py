"""DTO de input para o caso de uso SalvarPerfilEstruturado."""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.perfil_estruturado.domain.perfil_estruturado import (
    Certificacao,
    ExperienciaProfissional,
    FormacaoAcademica,
    Idioma,
    PerfilEstruturado,
)
from jobsync.shared_kernel.domain.contato import ContatoDoCandidato


@dataclass(frozen=True)
class SalvarPerfilEstruturadoInputDto:
    """Dados de entrada do caso de uso, vindos da interface (Streamlit)."""

    perfil_identificador: str
    nome_completo: str
    email: str
    linkedin: str
    resumo_profissional: str
    experiencias: tuple[ExperienciaProfissional, ...]
    formacoes: tuple[FormacaoAcademica, ...]
    certificacoes: tuple[Certificacao, ...]
    idiomas: tuple[Idioma, ...]
    tecnologias: tuple[str, ...]
    gravar_elucidacoes_no_perfil: bool | None = None
    """Nulo mantém o valor do perfil salvo (ou ligado, num perfil novo)."""
    titulo_profissional: str = ""
    contato: ContatoDoCandidato = ContatoDoCandidato()


@dataclass(frozen=True)
class SalvarPerfilEstruturadoOutputDto:
    """Perfil salvo e as tecnologias que as skills das experiências acrescentaram às gerais."""

    perfil: PerfilEstruturado
    tecnologias_incluidas: tuple[str, ...]
