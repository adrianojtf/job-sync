"""Value Object: o perfil que sustenta o rascunho do currículo adaptado (JOB-0052).

O rascunho nasce do perfil estruturado do candidato. Este modelo guarda só o que a avaliação de
coerência precisa do perfil, na linguagem do domínio de currículo.
"""
from __future__ import annotations

from dataclasses import dataclass

from jobsync.curriculo.domain.avaliacao_experiencia import ExperienciaParaAvaliacao
from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr


@dataclass(frozen=True)
class IdiomaDoPerfil:
    idioma: str
    nivel: str = ""
    """Nível como o usuário o escreve (Básico a Nativo); nunca é convertido em CEFR."""
    nivel_cefr: NivelCefr | None = None

    @property
    def como_texto(self) -> str:
        """O idioma como aparece no currículo, por exemplo "Inglês — Avançado (C1)"."""
        partes = [self.idioma.strip()]
        if self.nivel.strip():
            partes.append(f"— {self.nivel.strip()}")
        if self.nivel_cefr is not None:
            partes.append(f"({self.nivel_cefr.value})")
        return " ".join(partes)


@dataclass(frozen=True)
class PerfilDeOrigem:
    termos_pessoais: tuple[str, ...]
    """Nome, e-mail e links do candidato: removidos do texto antes de ele ir a um provedor de IA."""
    resumo_profissional: str
    experiencias: tuple[ExperienciaParaAvaliacao, ...]
    tecnologias: tuple[str, ...]
    idiomas: tuple[IdiomaDoPerfil, ...] = ()
    titulo_profissional: str = ""
    """O título que o próprio candidato escolheu; é o recurso quando o cargo-alvo não foi exercido."""

    def __post_init__(self) -> None:
        object.__setattr__(self, "idiomas", tuple(self.idiomas))
        object.__setattr__(self, "termos_pessoais", tuple(self.termos_pessoais))
        object.__setattr__(self, "experiencias", tuple(self.experiencias))
        object.__setattr__(self, "tecnologias", tuple(self.tecnologias))

    @property
    def texto_base(self) -> str:
        """O perfil inteiro em texto: o fato que sustenta o resumo e as competências do rascunho."""
        blocos = [self.resumo_profissional.strip()]
        blocos.extend(self._texto_da_experiencia(experiencia) for experiencia in self.experiencias)
        if self.tecnologias:
            blocos.append(f"Tecnologias: {', '.join(self.tecnologias)}")
        return "\n\n".join(bloco for bloco in blocos if bloco.strip())

    @staticmethod
    def _texto_da_experiencia(experiencia: ExperienciaParaAvaliacao) -> str:
        cabecalho = f"{experiencia.cargo} - {experiencia.empresa}"
        if experiencia.periodo.strip():
            cabecalho = f"{cabecalho} ({experiencia.periodo})"
        return f"{cabecalho}\n{experiencia.texto_completo}".strip()
