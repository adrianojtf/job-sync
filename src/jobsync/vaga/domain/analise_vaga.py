"""Value objects e entidade para análise de descrição de vaga."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Tuple

from jobsync.shared_kernel.domain.nivel_cefr import NivelCefr


class CategoriaRequisitoTecnico(Enum):
    """Categorias gerais de requisitos técnicos extraídos de uma vaga."""

    TECNOLOGIA = auto()
    FERRAMENTA = auto()
    HABILIDADE = auto()
    METODOLOGIA = auto()
    OUTRA = auto()
    BANCO_DE_DADOS = auto()
    IDIOMA = auto()
    FORMACAO = auto()
    CERTIFICACAO = auto()
    SOFT_SKILL = auto()
    SETOR = auto()


class TipoRequisitoTecnico(Enum):
    """Classificação do requisito técnico quanto à sua natureza."""

    EXPLICITO = auto()
    IMPLICITO = auto()
    AMBIGUO = auto()


class OrigemRequisitoTecnico(Enum):
    """Origem do requisito técnico para auditoria e rastreabilidade."""

    DESCRICAO_VAGA = auto()
    INTERPRETACAO = auto()
    DESCONHECIDA = auto()


class ImportanciaRequisito(Enum):
    """Importância do requisito para a vaga: do eliminatório ao contexto."""

    OBRIGATORIO = auto()
    ESPERADO = auto()
    DESEJAVEL = auto()
    CONTEXTO = auto()


class ProfundidadeExigida(Enum):
    """Profundidade de conhecimento que a vaga pede para o requisito."""

    NOCOES = auto()
    BASICO = auto()
    SOLIDO = auto()
    AVANCADO = auto()


class Senioridade(Enum):
    JUNIOR = auto()
    PLENO = auto()
    SENIOR = auto()


@dataclass(frozen=True)
class VersaoExigida:
    """Versão pedida pela vaga ("Java 11 ou superior" é `ou_superior`; "Java 25" é exata)."""

    valor: str
    ou_superior: bool = False

    def __post_init__(self) -> None:
        if not self.valor or not self.valor.strip():
            raise ValueError("A versão exigida não pode ser vazia.")


@dataclass(frozen=True)
class RequisitoTecnico:
    """Requisito extraído da vaga.

    Os campos a partir de `importancia` são opcionais; os valores padrão (esperado e incerto)
    evitam eliminar o candidato quando a importância não foi determinada, como nos dados antigos.
    """

    nome: str
    categoria: CategoriaRequisitoTecnico
    tipo: TipoRequisitoTecnico
    origem: OrigemRequisitoTecnico
    importancia: ImportanciaRequisito = ImportanciaRequisito.ESPERADO
    importancia_incerta: bool = True
    profundidade: ProfundidadeExigida | None = None
    anos_minimos: int | None = None
    versao: VersaoExigida | None = None
    grupo: str | None = None
    grupo_aberto: bool = False
    trecho_origem: str | None = None
    barreira: bool = False
    descritivo: bool = False
    nivel_minimo: NivelCefr | None = None

    def __post_init__(self) -> None:
        if not self.nome or not self.nome.strip():
            raise ValueError("O nome do requisito técnico não pode ser vazio.")
        if self.anos_minimos is not None and self.anos_minimos < 0:
            raise ValueError("Os anos mínimos de experiência não podem ser negativos.")
        if self.grupo is not None and not self.grupo.strip():
            raise ValueError("O grupo de alternativas não pode ser vazio.")


@dataclass(frozen=True)
class AnaliseVaga:
    requisitos: Tuple[RequisitoTecnico, ...]
    ambiguidade: Tuple[str, ...]
    texto_original: str
    senioridade: Senioridade | None = None

    def __post_init__(self) -> None:
        if not self.texto_original or not self.texto_original.strip():
            raise ValueError("O texto original da descrição de vaga não pode ser vazio.")
        if self.requisitos is None:
            raise ValueError("Os requisitos técnicos devem ser fornecidos como uma sequência.")
        if self.ambiguidade is None:
            raise ValueError("A ambiguidade deve ser fornecida como uma sequência.")
