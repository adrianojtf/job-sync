"""Domain Service: define a importância de um requisito a partir dos sinais do anúncio."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from jobsync.vaga.domain.analise_vaga import (
    CategoriaRequisitoTecnico,
    ImportanciaRequisito,
    ProfundidadeExigida,
    TipoRequisitoTecnico,
)
from jobsync.vaga.domain.classificador_de_importancia_port import ClassificacaoDeImportancia

LIMIAR_DE_CONFIANCA = 0.6


class SecaoDoAnuncio(Enum):
    REQUISITOS = auto()
    DESEJAVEL = auto()
    RESPONSABILIDADES = auto()
    EMPRESA = auto()
    SEM_SECAO = auto()


class TermoDeNivel(Enum):
    NOCOES = auto()
    BASICO = auto()
    FAMILIARIDADE = auto()
    SOLIDO = auto()
    AVANCADO = auto()
    PREFERABLY = auto()
    DIFERENCIAL = auto()


@dataclass(frozen=True)
class SinaisDeImportancia:
    """O que o anúncio diz sobre um requisito, antes de decidir sua importância."""

    categoria: CategoriaRequisitoTecnico
    tipo: TipoRequisitoTecnico
    secao: SecaoDoAnuncio = SecaoDoAnuncio.SEM_SECAO
    termo_de_nivel: TermoDeNivel | None = None
    ocorre_em_secoes_distintas: bool = False
    declarado_obrigatorio: bool = False


@dataclass(frozen=True)
class ImportanciaDefinida:
    importancia: ImportanciaRequisito
    incerta: bool
    profundidade: ProfundidadeExigida | None
    barreira: bool


_POR_SECAO = {
    SecaoDoAnuncio.REQUISITOS: ImportanciaRequisito.OBRIGATORIO,
    SecaoDoAnuncio.DESEJAVEL: ImportanciaRequisito.DESEJAVEL,
    SecaoDoAnuncio.RESPONSABILIDADES: ImportanciaRequisito.CONTEXTO,
    SecaoDoAnuncio.EMPRESA: ImportanciaRequisito.CONTEXTO,
}
_PROFUNDIDADE_POR_TERMO = {
    TermoDeNivel.NOCOES: ProfundidadeExigida.NOCOES,
    TermoDeNivel.BASICO: ProfundidadeExigida.BASICO,
    TermoDeNivel.SOLIDO: ProfundidadeExigida.SOLIDO,
    TermoDeNivel.AVANCADO: ProfundidadeExigida.AVANCADO,
}
_TERMOS_QUE_REBAIXAM = (TermoDeNivel.NOCOES, TermoDeNivel.BASICO, TermoDeNivel.PREFERABLY)
_UM_DEGRAU_ABAIXO = {
    ImportanciaRequisito.OBRIGATORIO: ImportanciaRequisito.ESPERADO,
    ImportanciaRequisito.ESPERADO: ImportanciaRequisito.DESEJAVEL,
}


class DefinirImportanciaDoRequisito:
    """Aplica, nesta ordem: a seção declarada, o termo de nível, as exceções por categoria.

    Sem seção declarada, vale a classificação do Jev se confiante; senão, esperado e incerto.
    """

    def definir(
        self, sinais: SinaisDeImportancia, classificacao: ClassificacaoDeImportancia | None = None
    ) -> ImportanciaDefinida:
        importancia, incerta = self._importancia_base(sinais, classificacao)
        importancia = self._aplicar_termo_de_nivel(importancia, sinais.termo_de_nivel)
        importancia = self._aplicar_ocorrencia_em_duas_secoes(importancia, sinais)
        importancia = self._aplicar_categoria(importancia, sinais)
        return ImportanciaDefinida(
            importancia=importancia,
            incerta=incerta,
            profundidade=_PROFUNDIDADE_POR_TERMO.get(sinais.termo_de_nivel),
            barreira=self._e_barreira(importancia, sinais),
        )

    @staticmethod
    def _importancia_base(
        sinais: SinaisDeImportancia, classificacao: ClassificacaoDeImportancia | None
    ) -> tuple[ImportanciaRequisito, bool]:
        if sinais.secao in _POR_SECAO:
            return _POR_SECAO[sinais.secao], False
        if classificacao is not None and classificacao.confianca >= LIMIAR_DE_CONFIANCA:
            return classificacao.importancia, False
        return ImportanciaRequisito.ESPERADO, True

    @staticmethod
    def _aplicar_termo_de_nivel(
        importancia: ImportanciaRequisito, termo: TermoDeNivel | None
    ) -> ImportanciaRequisito:
        if termo in _TERMOS_QUE_REBAIXAM:
            return _UM_DEGRAU_ABAIXO.get(importancia, importancia)
        if termo == TermoDeNivel.DIFERENCIAL and importancia != ImportanciaRequisito.CONTEXTO:
            return ImportanciaRequisito.DESEJAVEL
        return importancia

    @staticmethod
    def _aplicar_ocorrencia_em_duas_secoes(
        importancia: ImportanciaRequisito, sinais: SinaisDeImportancia
    ) -> ImportanciaRequisito:
        if sinais.ocorre_em_secoes_distintas and importancia == ImportanciaRequisito.DESEJAVEL:
            return ImportanciaRequisito.ESPERADO
        return importancia

    @staticmethod
    def _aplicar_categoria(
        importancia: ImportanciaRequisito, sinais: SinaisDeImportancia
    ) -> ImportanciaRequisito:
        if sinais.categoria == CategoriaRequisitoTecnico.SOFT_SKILL:
            if importancia == ImportanciaRequisito.OBRIGATORIO and not sinais.declarado_obrigatorio:
                return ImportanciaRequisito.ESPERADO
            if sinais.declarado_obrigatorio and importancia == ImportanciaRequisito.ESPERADO:
                return ImportanciaRequisito.OBRIGATORIO
        if (
            sinais.categoria == CategoriaRequisitoTecnico.IDIOMA
            and sinais.tipo == TipoRequisitoTecnico.IMPLICITO
            and not sinais.declarado_obrigatorio
        ):
            return ImportanciaRequisito.ESPERADO
        return importancia

    @staticmethod
    def _e_barreira(importancia: ImportanciaRequisito, sinais: SinaisDeImportancia) -> bool:
        if importancia != ImportanciaRequisito.OBRIGATORIO:
            return False
        if sinais.categoria == CategoriaRequisitoTecnico.IDIOMA:
            return sinais.declarado_obrigatorio
        return sinais.categoria == CategoriaRequisitoTecnico.SETOR
